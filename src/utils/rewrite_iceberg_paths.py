import boto3
import io
import fastavro
import json

def update_avro(s3_client, bucket_name, object_key, old_bucket_name_or_path, new_bucket_name_or_path):
    print(f"Updating AVRO file {object_key.split('/')[-1]}")

    # Store the file as byte object
    response = s3_client.get_object(Bucket=bucket_name, Key=object_key)

    # The file content is in response['Body']. Read it as binary.
    binary_content = response['Body'].read()

    # Use io.BytesIO to create a file-like object for fastavro to read from
    binary_stream = io.BytesIO(binary_content)

    # Open the Avro file using fastavro
    reader = fastavro.reader(binary_stream)

    # Read all records into a list
    records = list(reader)

    # Iterate over records in the Avro file
    for record in records:
        for key, value in record.items():
            # If it is a nested dictionary, check its items
            if isinstance(value, dict):  
                for k, v in value.items():
                    if type(v) is str:
                        if 's3a://' in v: 
                            value[k] = v.replace(old_bucket_name_or_path, new_bucket_name_or_path)        
    
            # If it's a list, check each element
            elif isinstance(value, list):
                for i in range(len(value)):
                    if isinstance(value[i], dict):
                        for k, v in value[i].items():
                            if type(v) is str:
                                if 's3a://' in v: 
                                    value[k] = v.replace(old_bucket_name_or_path, new_bucket_name_or_path)
            else:
                if type(value) is str:
                    if 's3a://' in value:
                        record[key] = value.replace(old_bucket_name_or_path, new_bucket_name_or_path)

    # Create a file-like object in memory to hold the Avro data
    output = io.BytesIO()

    # Read the schema from the input AVRO file
    schema = reader.schema
    
    # Write the data to the in-memory file using fastavro
    fastavro.writer(output, schema, records)
    
    # Move the cursor to the start of the file-like object to read from it
    output.seek(0)
    
    # Upload the Avro file to S3
    s3_client.put_object(Bucket=bucket_name, Key=object_key, Body=output.getvalue())
    print(f"SUCCESSFULLY updated AVRO file {object_key.split('/')[-1]}")

def update_json(s3_client, bucket_name, object_key, old_bucket_name_or_path, new_bucket_name_or_path):
    print(f"Updating JSON file {object_key.split('/')[-1]}")
    
    # Read JSON file from S3
    response = s3_client.get_object(Bucket=bucket_name, Key=object_key)
    json_content = response['Body'].read().decode('utf-8')
    
    # Load the JSON data into a Python object
    data = json.loads(json_content)
    
    # Function to search and replace a value in the JSON structure
    def replace_value(json_data, target_value, replacement_value):
        if isinstance(json_data, dict):  # If it's a dictionary, iterate over the keys and values
            for key, value in json_data.items():
                if type(value) is str:
                        if 's3a://' in value: 
                            json_data[key] = value.replace(old_bucket_name_or_path, new_bucket_name_or_path)
                else:
                    replace_value(value, target_value, replacement_value) # Recursively call for nested values
        
        elif isinstance(json_data, list):  # If it's a list, iterate over the items
            for index, item in enumerate(json_data):
                if 's3a://' in item:
                    json_data[index] = item.replace(old_bucket_name_or_path, new_bucket_name_or_path)
                else:
                    replace_value(item, target_value, replacement_value)  # Recursively call for nested items

    # Replace the old_bucket_name_or_path with the new_bucket_name_or_path
    replace_value(data, old_bucket_name_or_path, new_bucket_name_or_path)
                                
    # Convert the modified data back to JSON
    modified_json_content = json.dumps(data, indent = 4)

    print(modified_json_content)
    
    # Upload the modified JSON back to S3
    s3_client.put_object(Bucket=bucket_name, Key=object_key, Body=modified_json_content)
    print(f"SUCCESSFULLY updated JSON file {object_key.split('/')[-1]}")

def find_most_recent_metadata_json(s3_client, bucket_name, folder_path_to_metadata):
    # List objects in the specified folder
    response = s3_client.list_objects_v2(Bucket = bucket_name, Prefix = folder_path_to_metadata)
    
    # Create an empty dictionary that will have each metadata.json file name and its last updated time
    filename_lastupdate_dict = {}
    
    # Check if the response contains 'Contents' (i.e., objects exist)
    if 'Contents' in response:
        for obj in response['Contents']:
            object_key = obj['Key']
            
            # Get the file extension
            file_extension = object_key.split('.')[-1]
            
            if file_extension == 'json':
                    # Read JSON file from S3
                    response = s3_client.get_object(Bucket=bucket_name, Key=object_key)
                    json_content = response['Body'].read().decode('utf-8')
        
                    # Load the JSON data into a Python object
                    data = json.loads(json_content)
                    
                    filename_lastupdate_dict[object_key] = data['last-updated-ms']
                    
    # Find the most recent time (max value)
    most_recent_time = max(filename_lastupdate_dict.values())

    # Find the key corresponding to the most recent time
    most_recent_event = [key for key, value in filename_lastupdate_dict.items() if value == most_recent_time][0]
    
    # Print the key-value pair
    print(f"Use this path to in the Iceberg register command s3://{s3_bucket_name_w_metadata_to_update}/{most_recent_event}. This is the newest most recent metadata.json")

def main(s3_bucket_name_w_metadata_to_update,
        folder_path_to_metadata,
        old_s3_bucket_name_or_path,
        new_s3_bucket_name_or_path,
        aws_access_key_id,
        aws_secret_access_key,
        endpoint_url):
    
    # Initialize a session using Amazon S3
    s3 = boto3.client(
        's3',
        aws_access_key_id=aws_access_key_id,
        aws_secret_access_key=aws_secret_access_key,
        endpoint_url=endpoint_url,
    )

    # List objects in the specified folder
    response = s3.list_objects_v2(Bucket = s3_bucket_name_w_metadata_to_update, Prefix = folder_path_to_metadata)

    # Check if the response contains 'Contents' (i.e., objects exist)
    if 'Contents' in response:
        for obj in response['Contents']:
            object_key = obj['Key']
            
            # Get the file extension
            file_extension = object_key.split('.')[-1]
            
            if file_extension == 'avro':
                update_avro(s3, s3_bucket_name_w_metadata_to_update, object_key, old_s3_bucket_name_or_path, new_s3_bucket_name_or_path)
            
            elif file_extension == 'json':
                update_json(s3, s3_bucket_name_w_metadata_to_update, object_key, old_s3_bucket_name_or_path, new_s3_bucket_name_or_path)
                
    else:
        raise Exception(f"No objects found in s3://{s3_bucket_name_w_metadata_to_update}/{folder_path_to_metadata}")
    
    # Print the file name of the most recent metadata.json file. This can be used as an input for the register command
    find_most_recent_metadata_json(s3, s3_bucket_name_w_metadata_to_update, folder_path_to_metadata)

if __name__ == "__main__":
    s3_bucket_name_w_metadata_to_update = '<s3 bucket name>' #'<s3 bucket name that has the Iceberg metadata that you want to update>' # ex. register-iceberg-2ut1suuihxyq 
    folder_path_to_metadata = '<path to the Iceberg metadata folder in the ^ bucket>'#'<path to the Iceberg metadata folder in the ^ bucket>' # ex. iceberg/iceberg.db/sampledataicebergtable/metadata/ 
    old_s3_bucket_name_or_path = '<old bucket name>'#'<name of S3 bucket or the S3 file path that you want to replace in the Iceberg metadata>' # ex. glue-iceberg-from-jars-s3bucket-2ut1suuihxyq   
    new_s3_bucket_name_or_path = '<new bucket name>'#'<when you find an instance of ^ what you want to replace it with IE. the name of the S3 bucket or file path the metadata was moved to>' # ex. register-iceberg-2ut1suuihxyq

    aws_access_key_id= "<access_key_id>"
    aws_secret_access_key= "<secret_access_key>"
    endpoint_url="<endpoint_url>" # example 'https://s3.us-south.cloud-object-storage.appdomain.cloud',

    main(
        s3_bucket_name_w_metadata_to_update,
        folder_path_to_metadata,
        old_s3_bucket_name_or_path,
        new_s3_bucket_name_or_path,
        aws_access_key_id,
        aws_secret_access_key,
        endpoint_url
    )   

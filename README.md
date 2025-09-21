## Usage

This utility updates S3 bucket names or paths in Iceberg metadata files (AVRO and JSON) stored in S3.

### Prerequisites

- Python 3.9+
- [boto3](https://pypi.org/project/boto3/)
- [fastavro](https://pypi.org/project/fastavro/)
- Ccredentials with access to the relevant S3 buckets

### Example

Edit the variables in [`src/utils/rewrite_iceberg_paths.py`](src/utils/rewrite_iceberg_paths.py) under `if __name__ == "__main__":`:

```python
s3_bucket_name_w_metadata_to_update = '<s3 bucket name>'
folder_path_to_metadata = '<path to the Iceberg metadata folder in the bucket>'
old_s3_bucket_name_or_path = '<old bucket name or path>'
new_s3_bucket_name_or_path = '<new bucket name or path>'
aws_access_key_id = "<access_key_id>"
aws_secret_access_key = "<secret_access_key>"
endpoint_url = "<endpoint_url>"  # e.g., 'https://s3.us-south.cloud-object-storage.appdomain.cloud'
```

Then run:

```sh
python src/utils/rewrite_iceberg_paths.py
```

The script will:
- Iterate through all AVRO and JSON files in the specified S3 folder.
- Replace all occurrences of the old bucket name/path with the new one in S3 URIs.
- Upload the modified files back to S3.
- Print the path to the most recent `metadata.json` file for use with the Iceberg register command.

See [`src/utils/rewrite_iceberg_paths.py`](src/utils/rewrite_iceberg_paths.py) for implementation details.
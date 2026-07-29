import os
import boto3

ACTION_TAG_KEY = "next_action"

LAMBDA_PROJECT_TAG_KEY = "project"
LAMBDA_ENVIRONMENT_TAG_KEY = "environment"

LAMBDA_PROJECT_TAG_VALUE = os.environ["LAMBDA_PROJECT_TAG_VALUE"]
LAMBDA_ENVIRONMENT_TAG_VALUE = os.environ["LAMBDA_ENVIRONMENT_TAG_VALUE"]

BASE_FILTERS = [
    {
        'Name': f"tag:{LAMBDA_PROJECT_TAG_KEY}",
                'Values': [os.environ['LAMBDA_PROJECT_TAG_VALUE']]
    },
    {
        'Name': f"tag:{LAMBDA_ENVIRONMENT_TAG_KEY}",
                'Values': [os.environ['LAMBDA_ENVIRONMENT_TAG_VALUE']]
    },
]

BASE_FILTERS_RDS = [
    {
        'Key': LAMBDA_PROJECT_TAG_KEY,
                'Value': os.environ['LAMBDA_PROJECT_TAG_VALUE']
    },
    {
        'Key': LAMBDA_ENVIRONMENT_TAG_KEY,
                'Value': os.environ['LAMBDA_ENVIRONMENT_TAG_VALUE']
    },
]

CURRENT_REGION = boto3.session.Session().region_name # type: ignore
ACCOUNT_ID = boto3.client("sts").get_caller_identity()["Account"]

def tag_list_contains_all_required_tags(tag_list, required_tags):
    return all(
        item in tag_list_transform(tag_list)
        for item in tag_list_transform(required_tags)
    )

def tag_list_transform(tag_list):
    return [f"{tag['Key']}:{tag['Value']}" for tag in tag_list]

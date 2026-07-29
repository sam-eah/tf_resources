import argparse
import boto3
from src.asg import make_asg_resource
from src.cw import make_cw_resource
from src.ec2 import make_ec2_resource
from src.rds import make_rds_resource
from src.rs import make_rs_resource


cloudwatch = boto3.client("cloudwatch")
autoscaling = boto3.client("autoscaling")
rds = boto3.client("rds")
ec2 = boto3.client("ec2")
redshift = boto3.client("redshift")

RESOURCE_GROUPS = [
    make_cw_resource(cloudwatch),
    make_asg_resource(autoscaling),
    make_rds_resource(rds),
    make_ec2_resource(ec2),
    make_rs_resource(redshift),
]

def start():
    for resource_group in RESOURCE_GROUPS:
        resources = resource_group.fetch("start")
        resources = resource_group.start(resources)
        resources = resource_group.tag(resources, "stop")

    return {
        "message": "All done. resources started. It Will take 10 to 15 minutes before all and up and running."
    }

def stop():
    for resource_group in RESOURCE_GROUPS:
        resources = resource_group.fetch("stop")
        resources = resource_group.stop(resources)
        resources = resource_group.tag(resources, "start")

    return {
        "message": "All done. resources stopped. It Will take 10 to 15 minutes before all is shutdown."
    }

def get_status():
    res = [{
        resource_group.format: resource_group.to_list(resource_group.fetch(None))
    } for resource_group in RESOURCE_GROUPS]

    return {
        "statusCode": 200,
        "headers": {
            "Content-Type": "application/json"
        },
        "body": res
    } 

ACTIONS = {
    "start": start,
    "stop": stop,
    "get_status": get_status,
}


def lambda_handler(event, context):
    print(event)
    action = event["action"]

    handler = ACTIONS.get(action)

    if not handler:
        return {
            "error": f'action "{action}" not defined. only valid actions are: {ACTIONS.keys()}'
        }
    print(f"starting {action} action")

    return handler()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "command",
        choices=ACTIONS.keys(),
    )
    args = parser.parse_args()
    lambda_handler({"action": args.command}, {})
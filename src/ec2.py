

from typing import Optional

from src.utils import ACTION_TAG_KEY, BASE_FILTERS
from src.resource_handler import ResourceHandler


EC2_STATES_CODE = {
    "0": "pending",
    "16": "running",
    "32": "shutting-down",
    "48": "terminated",
    "64": "stopping",
    "80": "stopped",
}

def make_ec2_resource(ec2):

    def fetch(tag: Optional[str] = None):
        """
        list of EC2 resources with given tag and meeting the filter requirements
        """
        filters = BASE_FILTERS + (
            [{"Name": f"tag:{ACTION_TAG_KEY}", "Values": ([tag] if tag else ["*"])}]
        )
        print("fetching EC2 with following tags:", filters)
        response = ec2.describe_instances(Filters=filters)
        print(response)
        if response:
            instances = []
            for reservation in response["Reservations"]:
                for instance in reservation["Instances"]:
                    instances.append(instance)
            return instances
        print("an error occured getting the EC2 resources")
        return []

    def tag(resources: list, next_tag: str):
        if len(resources) > 0:
            instanceIds=[instance["InstanceId"] for instance in resources]
            response = ec2.create_tags(
                Resources=instanceIds,
                Tags=[{"Key": ACTION_TAG_KEY, "Value": next_tag}]
            )
            print(response)
            print(f"Tagged instances {instanceIds} with {next_tag}")
        else:
            print("nothing to tag.")
        return resources

    def start(resources: list):
        if len(resources) > 0:
            instanceIds=[instance["InstanceId"] for instance in resources]
            ec2.start_instances(InstanceIds=instanceIds)
            print(f"started: {instanceIds}")
        else:
            print("no instance to start")
        return resources

    def stop(resources: list):
        if len(resources) > 0:
            instanceIds=[instance["InstanceId"] for instance in resources]
            ec2.stop_instances(InstanceIds=instanceIds)
            print(f"stopped: {instanceIds}")
        else:
            print("no instance to stop")
        return resources

    return ResourceHandler(
        format="EC2",
        fetch=fetch,
        start=start,
        stop=stop,
        tag=tag,
        to_list=lambda resources: [{
            'instance_id': resource['InstanceId'],
            'state': EC2_STATES_CODE[str(resource['State']['Code'])],
            'next_action': next(tag['Value'] for tag in resource['Tags'] if tag['Key'] == ACTION_TAG_KEY),
        } for resource in resources]
    )
        

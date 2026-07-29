from src.resource_handler import ResourceHandler
import json
import os
from typing import Optional

from src.utils import ACTION_TAG_KEY, BASE_FILTERS


ASG_LIST = json.loads(os.environ["ASG_LIST"])

def make_asg_resource(asg):

    def fetch(tag: Optional[str] = None) -> list:
        """
        list of ASG resources with given tag and meeting the filter requirements
        """
        filters = BASE_FILTERS + (
            [{"Name": f"tag:{ACTION_TAG_KEY}", "Values": [tag]}] if tag else []
        )
        response = asg.describe_auto_scaling_groups(Filters=filters)
        print(f"ASG with tags {filters}:", response)
        if response is None:
            print("an error occured getting the asg resources")
            return []
        return response["AutoScalingGroups"]

    def tag(resources: list, next_tag: str):
        for resource in resources:
            response = asg.create_or_update_tags(
                Tags=[
                    {
                        "ResourceType": "auto-scaling-group",  # these 2 properties are required despite not being marked as such in boto3 doc
                        "PropagateAtLaunch": True,
                        "ResourceId": resource["AutoScalingGroupName"],
                        "Key": ACTION_TAG_KEY,
                        "Value": next_tag,
                    },
                ],
            )
            if response["ResponseMetadata"]["HTTPStatusCode"] != 200:
                print(f"An error occured tagging ASG {resource['AutoScalingGroupName']}.")
                return resources
            print(f"Tagged ASG {resource['AutoScalingGroupName']} : {next_tag}.")
        return resources

    def start(resources: list):
        for resource in resources:
            # find this resource in the lambda env variable list of dict
            var_dict = next(
                item
                for item in ASG_LIST
                if item["name"] == resource["AutoScalingGroupName"]
            )
            response = asg.update_auto_scaling_group(
                AutoScalingGroupName=resource["AutoScalingGroupName"],
                MinSize=var_dict["min"],
                MaxSize=var_dict["max"],
                DesiredCapacity=var_dict["desired"],
            )
            if response["ResponseMetadata"]["HTTPStatusCode"] != 200:
                print(f"An error occured trying to set ASG {resource['AutoScalingGroupName']} capcacity to {var_dict['desired']}.")
                return resources
            print(f"Set ASG {resource['AutoScalingGroupName']} capcacity to {var_dict['desired']}, instances should be starting.")
        return resources

    def stop(resources):
        for resource in resources:
            response = asg.update_auto_scaling_group(
                AutoScalingGroupName=resource["AutoScalingGroupName"],
                MinSize=0,
                MaxSize=0,
                DesiredCapacity=0,
            )
            if response["ResponseMetadata"]["HTTPStatusCode"] != 200:
                print(f"An error occured trying to set ASG {resource['AutoScalingGroupName']} capcacity to 0.")
                return resources
            print(f"Set ASG {resource['AutoScalingGroupName']} capacity to 0, {len(resource['Instances'])} instances should be stopping.")
        return resources

    
    return ResourceHandler(
        format="ASG",
        fetch=fetch,
        start=start,
        stop=stop,
        tag=tag,
        to_list=lambda resources: [{
            'auto_scaling_group_name': resource['AutoScalingGroupName'],
            'current_capacity': len(resource['Instances']),
            'next_action': next(tag['Value'] for tag in resource['Tags'] if tag['Key'] == ACTION_TAG_KEY),
        } for resource in resources]
    )

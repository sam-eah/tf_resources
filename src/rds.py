
import time
from typing import Optional

from src.utils import ACTION_TAG_KEY, BASE_FILTERS_RDS
from src.resource_handler import ResourceHandler
from src.utils import tag_list_contains_all_required_tags


def make_rds_resource(rds):

    def fetch(tag: Optional[str] = None):
        filters = BASE_FILTERS_RDS + (
            [{"Key": ACTION_TAG_KEY, "Value": tag}] if tag else []
        )
        response = rds.describe_db_clusters()
        # tag filters don't work for rds, so we do it afterwards
        if response is None:
            print("an error occured getting the rds resources")
            return []
        filtered_response = [
            dbcluster
            for dbcluster in response["DBClusters"]
            if tag_list_contains_all_required_tags(dbcluster["TagList"], filters)
        ]
        print(f"DB clusters with tags {filters}:", filtered_response)
        return filtered_response
        

    def tag(resources: list, next_tag: str):
        for resource in resources:
            response = rds.add_tags_to_resource(
                ResourceName=resource["DBClusterArn"],
                Tags=[
                    {
                        "Key": ACTION_TAG_KEY,
                        "Value": next_tag,
                    },
                ],
            )
            if response["ResponseMetadata"]["HTTPStatusCode"] == 200:
                print(f"Tagged DB cluster {resource['DBClusterArn']} : {next_tag}")
            else:
                print(f"An error occured tagging DB cluster {resource['DBClusterArn']}")
        return resources

    def _waitForDesiredSatus(resources, status: str):
        """
        Better not to use, db cluster take ~15min to start/stop
        """
        while any(resource["Status"] != status for resource in resources):
            print(f"Waiting for all db clusters to be {status}...")
            time.sleep(10)
            resources = fetch()
            print(f"DB clusters: {resources}")
        print(f"all db clusters are {status}!")

    def start_resources(resources):
        for resource in resources:
            if resource['Status'] == "available":
                print(f"RDS cluster {resource['DBClusterIdentifier']} is already available.")
                return resources
            response = rds.start_db_cluster(
                DBClusterIdentifier=resource["DBClusterIdentifier"]
            )
            if response["ResponseMetadata"]["HTTPStatusCode"] != 200:
                print(f"An error occured trying to start RDS cluster {resource['DBClusterIdentifier']}.")
                return resources 
            print(f"RDS cluster {resource['DBClusterIdentifier']} is starting.")
            # _waitForDesiredSatus("available")
        return resources

    def stop_resources(resources):
        for resource in resources:
            if resource['Status'] == "stopped":
                print(f"RDS cluster {resource['DBClusterIdentifier']} is already stopped.")
                return resources
            response = rds.stop_db_cluster(
                DBClusterIdentifier=resource["DBClusterIdentifier"]
            )
            if response["ResponseMetadata"]["HTTPStatusCode"] != 200:
                print(f"An error occured trying to stop RDS cluster {resource['DBClusterIdentifier']}.")
                return resources
            print(f"RDS cluster {resource['DBClusterIdentifier']} is stopping.")
            # _waitForDesiredSatus("stopped")
        return resources


    return ResourceHandler(
          format="RDS",
          fetch=fetch,
          start=start_resources,
          stop=stop_resources,
          tag=tag,
          to_list=lambda resources: [{
            'cluster_id': resource['DBClusterIdentifier'],
            'status': resource['Status'],
            'next_action': next(tag['Value'] for tag in resource['TagList'] if tag['Key'] == ACTION_TAG_KEY),
        } for resource in resources],
      )

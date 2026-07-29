
import time
from typing import Optional

from src.resource_handler import ResourceHandler
from src.utils import ACTION_TAG_KEY, LAMBDA_ENVIRONMENT_TAG_KEY, LAMBDA_PROJECT_TAG_KEY, CURRENT_REGION, ACCOUNT_ID, LAMBDA_PROJECT_TAG_VALUE, LAMBDA_ENVIRONMENT_TAG_VALUE


def make_rs_resource(rs):
    
    def _is_running(redshift_id):
        response = rs.describe_clusters(ClusterIdentifier=redshift_id)
        for cluster in response["Clusters"]:
            cluster_status = cluster["ClusterStatus"]
            if "available" not in cluster_status:
                print(f"redshift {redshift_id} in {cluster_status} state instead of running state")
                return False
        return True


    def _is_stopped(redshift_id):
        response = rs.describe_clusters(ClusterIdentifier=redshift_id)
        for cluster in response["Clusters"]:
            cluster_status = cluster["ClusterStatus"]
            if "paused" != cluster_status:
                print(f"redshift {redshift_id} in {cluster_status} state instead of stopped state")
                return False
        return True
    
    def fetch(tag: Optional[str] = None) -> list:
        """
        list of redshift resources with given tag and meeting the filter requirements
        """
        response = rs.describe_clusters(
            TagKeys=[LAMBDA_PROJECT_TAG_KEY, LAMBDA_ENVIRONMENT_TAG_KEY],
            TagValues=[
                LAMBDA_PROJECT_TAG_VALUE,
                LAMBDA_ENVIRONMENT_TAG_VALUE,
            ],
        )

        return [
            cluster
            for cluster in response["Clusters"]
            if (
                any(
                    tag["Key"] == LAMBDA_PROJECT_TAG_KEY
                    and tag["Value"] == LAMBDA_PROJECT_TAG_VALUE
                    for tag in cluster["Tags"]
                )
                and any(
                    tag["Key"] == LAMBDA_ENVIRONMENT_TAG_KEY
                    and tag["Value"] == LAMBDA_ENVIRONMENT_TAG_VALUE
                    for tag in cluster["Tags"]
                )
                and any(
                    tag["Key"] == ACTION_TAG_KEY
                    and (tag["Value"] == tag if tag else True)
                    for tag in cluster["Tags"]
                )
            )
        ]

    def tag(resources, next_tag: str):
        for resource in resources:
            response = rs.create_tags(
                ResourceName=f"arn:aws:redshift:{CURRENT_REGION}:{ACCOUNT_ID}:cluster:{resource['ClusterIdentifier']}",
                Tags=[{"Key": ACTION_TAG_KEY, "Value": next_tag}],
            )
            print(response)
            print(f"Tagged Redshift cluster {resource['ClusterIdentifier']} with {next_tag}")
        return resources

    def start(resources):
        for resource in resources:
            redshift_id = resource["ClusterIdentifier"]
            started = _is_running(redshift_id)
            while not started:
                try:
                    rs.resume_cluster(ClusterIdentifier=redshift_id)
                    print("cluster started")
                    started = True
                except:
                    print("An exception occurred when starting the Redshift cluster. Starting again in 5 seconds.")
                    time.sleep(5)
                    started = _is_running(redshift_id)

            print(f"started: {redshift_id}")
        if not resources:
            print("no redshift cluster to start")
        return resources

    def stop(resources):
        for resource in resources:
            redshift_id = resource["ClusterIdentifier"]
            stopped = _is_stopped(redshift_id)
            while not stopped:
                try:
                    rs.pause_cluster(ClusterIdentifier=redshift_id)
                    print("cluster stopped")
                    stopped = True
                except:
                    print("An exception occurred when stopping the Redshift cluster. Stopping again in 5 seconds.")
                    time.sleep(5)
                    stopped = _is_stopped(redshift_id)

            print(f"stopped: {redshift_id}")
        if not resources:
            print("no redshift cluster to stop")
        return resources


    return ResourceHandler(
        format="RS",
        fetch=fetch,
        start=start,
        stop=stop,
        tag=tag,
        to_list=lambda resources: [{
            'cluster_id': resource['ClusterIdentifier'],
            'cluster_status': resource['ClusterStatus'],
            'next_action': next(tag['Value'] for tag in resource['Tags'] if tag['Key'] == ACTION_TAG_KEY),
        } for resource in resources],
    )



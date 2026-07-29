
from src.utils import ACTION_TAG_KEY, BASE_FILTERS_RDS
from src.resource_handler import ResourceHandler
from src.utils import tag_list_contains_all_required_tags


def make_cw_resource(cw):

    def fetch(self):
        filters = BASE_FILTERS_RDS + (
            [{"Key": ACTION_TAG_KEY, "Value": self.tag}] if self.tag else []
        )
        paginator = cw.get_paginator('describe_alarms')
        page_iterator = paginator.paginate(
            AlarmTypes=["MetricAlarm"],
        )
        # tag filters are not available for cw, so we do it ourself
        filtered_response = []

        for page in page_iterator:
            alarms = page["MetricAlarms"]
            print(f"found {len(alarms)} alarms")

            for alarm in alarms:
                try:
                    # this method will error for alarms outside of the project (because of the iam policy)
                    response = cw.list_tags_for_resource(ResourceARN=alarm["AlarmArn"])
                    tags = response["Tags"]
                    if tag_list_contains_all_required_tags(tags, filters) and ACTION_TAG_KEY in [tag["Key"] for tag in tags]:
                        alarm["Tags"] = tags
                        filtered_response.append(alarm)
                except Exception as e:
                    pass
        print(f"CW alarms with tags {filters}:", filtered_response)
        self.resources = filtered_response
        return self

    def tag(self, next_tag):
        for resource in self.resources:
            response = cw.tag_resource(
                ResourceARN=resource["AlarmArn"],
                Tags=[
                    {
                        "Key": ACTION_TAG_KEY,
                        "Value": next_tag,
                    },
                ],
            )
            if response["ResponseMetadata"]["HTTPStatusCode"] == 200:
                print(f"Tagged CW alarm {resource['AlarmArn']} : {next_tag}.")
            else:
                print(f"An error occured tagging ASG {resource['AlarmArn']}.")
        self.tag = next_tag
        return self

    def start(self):
        if len(self.resources) > 0:
            alarmNames = [alarm["AlarmName"] for alarm in self.resources]
            response = cw.enable_alarm_actions(AlarmNames=alarmNames)
            if response["ResponseMetadata"]["HTTPStatusCode"] == 200:
                print(f"Enabled CW alarms {alarmNames}.")
            else:
                print(f"An error occured trying to enable alarms {alarmNames}.")
        else:
            print("nothing to do.")
        return self

    def stop(self):
        if len(self.resources) > 0:
            alarmNames = [alarm["AlarmName"] for alarm in self.resources]
            response = cw.disable_alarm_actions(AlarmNames=alarmNames)
            if response["ResponseMetadata"]["HTTPStatusCode"] == 200:
                print(f"Disabled CW alarms {alarmNames}.")
            else:
                print(f"An error occured trying to disable alarms {alarmNames}.")
        else:
            print("nothing to do.")
        return self

    return ResourceHandler(
        format="CW",
        fetch=fetch,
        start=start,
        stop=stop,
        tag=tag,
        to_list=lambda resources: [{
            'name': resource['AlarmName'],
            'actions_enabled': resource["ActionsEnabled"],
            'next_action': next(tag['Value'] for tag in resource['Tags'] if tag['Key'] == ACTION_TAG_KEY),
        } for resource in resources]
    )

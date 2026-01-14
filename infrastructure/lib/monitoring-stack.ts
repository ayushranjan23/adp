import * as cdk from 'aws-cdk-lib';
import * as cloudwatch from 'aws-cdk-lib/aws-cloudwatch';
import * as sns from 'aws-cdk-lib/aws-sns';
import * as subscriptions from 'aws-cdk-lib/aws-sns-subscriptions';
import * as alarms from 'aws-cdk-lib/aws-cloudwatch';
import { DataPipelineStack } from './data-pipeline-stack';
import { Construct } from 'constructs';

export interface MonitoringStackProps extends cdk.StackProps {
  dataStack: DataPipelineStack;
}

/**
 * Monitoring and Alerting Stack
 * 
 * Sets up comprehensive CloudWatch monitoring, dashboards, and alarms
 * for the data pipeline infrastructure.
 */
export class MonitoringStack extends cdk.Stack {
  private sns: sns.Topic;
  private dashboard: cloudwatch.Dashboard;

  constructor(scope: Construct, id: string, props: MonitoringStackProps) {
    super(scope, id, props);

    // Create SNS topic for alarms
    this.sns = new sns.Topic(this, 'AlertTopic', {
      displayName: 'Data Pipeline Alerts',
    });

    // Create CloudWatch dashboard
    this.dashboard = this.createDashboard(props);

    // Create alarms for Lambda functions
    this.createLambdaAlarms(props);

    // Create alarms for DynamoDB
    this.createDynamoDbAlarms(props);

    // Create alarms for S3
    this.createS3Alarms(props);

    // Output SNS topic for subscription
    this.createOutputs();
  }

  /**
   * Create comprehensive CloudWatch dashboard
   */
  private createDashboard(props: MonitoringStackProps): cloudwatch.Dashboard {
    const dashboard = new cloudwatch.Dashboard(this, 'DataPipelineDashboard', {
      dashboardName: 'DataPipelineMonitoring',
    });

    // Lambda metrics
    dashboard.addWidgets(
      new cloudwatch.GraphWidget({
        title: 'Lambda Invocations',
        left: [
          props.dataStack.dataIngestionLambda.metricInvocations(),
          props.dataStack.dataTransformationLambda.metricInvocations(),
          props.dataStack.reportGenerationLambda.metricInvocations(),
        ],
      }),
      new cloudwatch.GraphWidget({
        title: 'Lambda Duration (ms)',
        left: [
          props.dataStack.dataIngestionLambda.metricDuration(),
          props.dataStack.dataTransformationLambda.metricDuration(),
          props.dataStack.reportGenerationLambda.metricDuration(),
        ],
      }),
      new cloudwatch.GraphWidget({
        title: 'Lambda Errors',
        left: [
          props.dataStack.dataIngestionLambda.metricErrors(),
          props.dataStack.dataTransformationLambda.metricErrors(),
          props.dataStack.reportGenerationLambda.metricErrors(),
        ],
      })
    );

    // DynamoDB metrics
    dashboard.addWidgets(
      new cloudwatch.GraphWidget({
        title: 'DynamoDB Consumed Capacity',
        left: [
          props.dataStack.metricsTable.metricConsumedReadCapacityUnits(),
          props.dataStack.metricsTable.metricConsumedWriteCapacityUnits(),
        ],
      }),
      new cloudwatch.GraphWidget({
        title: 'DynamoDB Item Count',
        left: [props.dataStack.metricsTable.metricItemCount()],
      })
    );

    return dashboard;
  }

  /**
   * Create alarms for Lambda functions
   */
  private createLambdaAlarms(props: MonitoringStackProps): void {
    const lambdaFunctions = [
      {
        name: 'DataIngestion',
        fn: props.dataStack.dataIngestionLambda,
      },
      {
        name: 'DataTransformation',
        fn: props.dataStack.dataTransformationLambda,
      },
      {
        name: 'ReportGeneration',
        fn: props.dataStack.reportGenerationLambda,
      },
    ];

    for (const { name, fn } of lambdaFunctions) {
      // Error rate alarm
      new alarms.Alarm(this, `${name}ErrorAlarm`, {
        metric: fn.metricErrors(),
        threshold: 5,
        evaluationPeriods: 2,
        alarmDescription: `Alert when ${name} Lambda has errors`,
        alarmName: `${name}-errors`,
        treatMissingData: alarms.TreatMissingData.NOT_BREACHING,
      }).addAlarmAction(new alarms.SnsAction(this.sns));

      // Duration alarm
      new alarms.Alarm(this, `${name}DurationAlarm`, {
        metric: fn.metricDuration(),
        threshold: 30000, // 30 seconds
        evaluationPeriods: 2,
        alarmDescription: `Alert when ${name} Lambda duration exceeds threshold`,
        alarmName: `${name}-duration`,
        treatMissingData: alarms.TreatMissingData.NOT_BREACHING,
      }).addAlarmAction(new alarms.SnsAction(this.sns));
    }
  }

  /**
   * Create alarms for DynamoDB
   */
  private createDynamoDbAlarms(props: MonitoringStackProps): void {
    // High consumed capacity alarm
    new alarms.Alarm(this, 'DynamoDbHighCapacityAlarm', {
      metric: props.dataStack.metricsTable.metricConsumedWriteCapacityUnits(),
      threshold: 1000,
      evaluationPeriods: 2,
      alarmDescription: 'Alert when DynamoDB consumed capacity is high',
      alarmName: 'dynamodb-high-capacity',
      treatMissingData: alarms.TreatMissingData.NOT_BREACHING,
    }).addAlarmAction(new alarms.SnsAction(this.sns));
  }

  /**
   * Create alarms for S3
   */
  private createS3Alarms(props: MonitoringStackProps): void {
    // S3 bucket size monitoring would typically be done via custom metrics
    // Placeholder for future enhancement
  }

  /**
   * Export outputs
   */
  private createOutputs(): void {
    new cdk.CfnOutput(this, 'SNSTopicArn', {
      value: this.sns.topicArn,
      description: 'SNS Topic ARN for alarm notifications',
    });

    new cdk.CfnOutput(this, 'DashboardURL', {
      value: `https://console.aws.amazon.com/cloudwatch/home#dashboards:name=${this.dashboard.dashboardName}`,
      description: 'CloudWatch Dashboard URL',
    });
  }
}

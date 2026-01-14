import * as cdk from 'aws-cdk-lib';
import * as s3 from 'aws-cdk-lib/aws-s3';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as apigateway from 'aws-cdk-lib/aws-apigateway';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as events from 'aws-cdk-lib/aws-events';
import * as targets from 'aws-cdk-lib/aws-events-targets';
import * as logs from 'aws-cdk-lib/aws-logs';
import * as path from 'path';
import { Construct } from 'constructs';

export interface DataPipelineStackProps extends cdk.StackProps {
  environment: string;
  projectName: string;
}

/**
 * Main Data Pipeline Stack
 * 
 * Creates all core AWS resources for the serverless data pipeline:
 * - S3 buckets for raw and processed data
 * - Lambda functions for data processing
 * - DynamoDB tables for storage
 * - API Gateway for REST endpoints
 * - Event-driven orchestration with EventBridge
 */
export class DataPipelineStack extends cdk.Stack {
  public readonly rawDataBucket: s3.Bucket;
  public readonly processedDataBucket: s3.Bucket;
  public readonly dataIngestionLambda: lambda.Function;
  public readonly dataTransformationLambda: lambda.Function;
  public readonly reportGenerationLambda: lambda.Function;
  public readonly metricsTable: dynamodb.Table;
  public readonly api: apigateway.RestApi;

  constructor(scope: Construct, id: string, props: DataPipelineStackProps) {
    super(scope, id, props);

    // Create S3 buckets
    this.rawDataBucket = this.createRawDataBucket(props);
    this.processedDataBucket = this.createProcessedDataBucket(props);

    // Create DynamoDB tables
    this.metricsTable = this.createMetricsTable(props);

    // Create IAM roles
    const lambdaExecutionRole = this.createLambdaExecutionRole();

    // Create Lambda functions
    this.dataIngestionLambda = this.createDataIngestionLambda(
      lambdaExecutionRole,
      props
    );
    this.dataTransformationLambda = this.createDataTransformationLambda(
      lambdaExecutionRole,
      props
    );
    this.reportGenerationLambda = this.createReportGenerationLambda(
      lambdaExecutionRole,
      props
    );

    // Create API Gateway
    this.api = this.createApiGateway(props);

    // Wire up S3 event triggers
    this.setupS3EventTriggers();

    // Setup scheduled processing with EventBridge
    this.setupScheduledProcessing();

    // Output important resource identifiers
    this.createOutputs();
  }

  /**
   * Create S3 bucket for raw data uploads
   */
  private createRawDataBucket(props: DataPipelineStackProps): s3.Bucket {
    const bucket = new s3.Bucket(this, 'RawDataBucket', {
      bucketName: `${props.projectName}-raw-data-${this.account}-${this.region}`,
      versioned: false,
      blockPublicAccess: s3.BlockPublicAccess.BLOCK_ALL,
      encryption: s3.BucketEncryption.S3_MANAGED,
      lifecycleRules: [
        {
          id: 'TransitionToGlacier',
          transitions: [
            {
              storageClass: s3.StorageClass.GLACIER,
              transitionAfter: cdk.Duration.days(90),
            },
          ],
          expiration: cdk.Duration.days(730), // 2 years
        },
      ],
      removalPolicy: cdk.RemovalPolicy.RETAIN,
      enforceSSL: true,
    });

    // Enable event notifications
    bucket.s3UrlForObject();

    return bucket;
  }

  /**
   * Create S3 bucket for processed data
   */
  private createProcessedDataBucket(props: DataPipelineStackProps): s3.Bucket {
    return new s3.Bucket(this, 'ProcessedDataBucket', {
      bucketName: `${props.projectName}-processed-data-${this.account}-${this.region}`,
      versioned: true,
      blockPublicAccess: s3.BlockPublicAccess.BLOCK_ALL,
      encryption: s3.BucketEncryption.S3_MANAGED,
      lifecycleRules: [
        {
          id: 'DeleteOldVersions',
          noncurrentVersionExpiration: cdk.Duration.days(90),
        },
      ],
      removalPolicy: cdk.RemovalPolicy.RETAIN,
      enforceSSL: true,
    });
  }

  /**
   * Create DynamoDB table for metrics storage
   */
  private createMetricsTable(props: DataPipelineStackProps): dynamodb.Table {
    return new dynamodb.Table(this, 'MetricsTable', {
      tableName: `${props.projectName}-metrics-${props.environment}`,
      partitionKey: {
        name: 'batchId',
        type: dynamodb.AttributeType.STRING,
      },
      sortKey: {
        name: 'timestamp',
        type: dynamodb.AttributeType.NUMBER,
      },
      billingMode: dynamodb.BillingMode.PAY_PER_REQUEST,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
      encryption: dynamodb.TableEncryption.AWS_MANAGED,
      pointInTimeRecovery: true,
      ttl: {
        attributeName: 'expirationTime',
        enabled: true,
      },
      globalSecondaryIndexes: [
        {
          indexName: 'EntityIdIndex',
          partitionKey: {
            name: 'entityId',
            type: dynamodb.AttributeType.STRING,
          },
          sortKey: {
            name: 'timestamp',
            type: dynamodb.AttributeType.NUMBER,
          },
          projectionType: dynamodb.ProjectionType.ALL,
        },
      ],
    });
  }

  /**
   * Create IAM role for Lambda execution
   */
  private createLambdaExecutionRole(): iam.Role {
    const role = new iam.Role(this, 'LambdaExecutionRole', {
      assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com'),
      managedPolicies: [
        iam.ManagedPolicy.fromAwsManagedPolicyName(
          'service-role/AWSLambdaBasicExecutionRole'
        ),
      ],
    });

    // Add inline policy for S3 access
    role.addToPrincipalPolicy(
      new iam.PolicyStatement({
        actions: [
          's3:GetObject',
          's3:PutObject',
          's3:ListBucket',
          's3:DeleteObject',
        ],
        resources: [
          `arn:aws:s3:::*-${this.account}-${this.region}/*`,
          `arn:aws:s3:::*-${this.account}-${this.region}`,
        ],
      })
    );

    // Add inline policy for DynamoDB access
    role.addToPrincipalPolicy(
      new iam.PolicyStatement({
        actions: [
          'dynamodb:GetItem',
          'dynamodb:PutItem',
          'dynamodb:UpdateItem',
          'dynamodb:Query',
          'dynamodb:Scan',
        ],
        resources: [`arn:aws:dynamodb:${this.region}:${this.account}:table/*`],
      })
    );

    // Add CloudWatch Logs access
    role.addToPrincipalPolicy(
      new iam.PolicyStatement({
        actions: ['logs:CreateLogGroup', 'logs:CreateLogStream', 'logs:PutLogEvents'],
        resources: [
          `arn:aws:logs:${this.region}:${this.account}:log-group:/aws/lambda/*`,
        ],
      })
    );

    return role;
  }

  /**
   * Create data ingestion Lambda function
   */
  private createDataIngestionLambda(
    executionRole: iam.Role,
    props: DataPipelineStackProps
  ): lambda.Function {
    return new lambda.Function(this, 'DataIngestionLambda', {
      functionName: `${props.projectName}-data-ingestion-${props.environment}`,
      runtime: lambda.Runtime.PYTHON_3_11,
      handler: 'index.handler',
      code: lambda.Code.fromAsset(
        path.join(__dirname, '../../src/lambdas/data-ingestion')
      ),
      role: executionRole,
      timeout: cdk.Duration.minutes(5),
      memorySize: 512,
      environment: {
        RAW_DATA_BUCKET: this.rawDataBucket.bucketName,
        PROCESSED_DATA_BUCKET: this.processedDataBucket.bucketName,
        ENVIRONMENT: props.environment,
      },
      loggingFormat: lambda.LoggingFormat.JSON,
      logRetention: logs.RetentionDays.TWO_WEEKS,
      description: 'Handles incoming data uploads and initial validation',
    });
  }

  /**
   * Create data transformation Lambda function
   */
  private createDataTransformationLambda(
    executionRole: iam.Role,
    props: DataPipelineStackProps
  ): lambda.Function {
    return new lambda.Function(this, 'DataTransformationLambda', {
      functionName: `${props.projectName}-data-transformation-${props.environment}`,
      runtime: lambda.Runtime.PYTHON_3_11,
      handler: 'index.handler',
      code: lambda.Code.fromAsset(
        path.join(__dirname, '../../src/lambdas/data-transformation')
      ),
      role: executionRole,
      timeout: cdk.Duration.minutes(10),
      memorySize: 1024,
      environment: {
        RAW_DATA_BUCKET: this.rawDataBucket.bucketName,
        PROCESSED_DATA_BUCKET: this.processedDataBucket.bucketName,
        METRICS_TABLE: this.metricsTable.tableName,
        ENVIRONMENT: props.environment,
      },
      loggingFormat: lambda.LoggingFormat.JSON,
      logRetention: logs.RetentionDays.TWO_WEEKS,
      description: 'Transforms raw data into analytics-ready format',
    });
  }

  /**
   * Create report generation Lambda function
   */
  private createReportGenerationLambda(
    executionRole: iam.Role,
    props: DataPipelineStackProps
  ): lambda.Function {
    return new lambda.Function(this, 'ReportGenerationLambda', {
      functionName: `${props.projectName}-report-generation-${props.environment}`,
      runtime: lambda.Runtime.PYTHON_3_11,
      handler: 'index.handler',
      code: lambda.Code.fromAsset(
        path.join(__dirname, '../../src/lambdas/report-generation')
      ),
      role: executionRole,
      timeout: cdk.Duration.minutes(15),
      memorySize: 1024,
      environment: {
        PROCESSED_DATA_BUCKET: this.processedDataBucket.bucketName,
        METRICS_TABLE: this.metricsTable.tableName,
        ENVIRONMENT: props.environment,
      },
      loggingFormat: lambda.LoggingFormat.JSON,
      logRetention: logs.RetentionDays.ONE_MONTH,
      description: 'Generates aggregated reports from processed data',
    });
  }

  /**
   * Create API Gateway for REST endpoints
   */
  private createApiGateway(props: DataPipelineStackProps): apigateway.RestApi {
    const api = new apigateway.RestApi(this, 'DataPipelineApi', {
      restApiName: `${props.projectName}-api-${props.environment}`,
      description: 'Data Pipeline REST API',
      deployOptions: {
        stageName: props.environment,
        loggingLevel: apigateway.MethodLoggingLevel.INFO,
        metricsEnabled: true,
        throttlingBurstLimit: 5000,
        throttlingRateLimit: 2000,
      },
      defaultCorsPreflightOptions: {
        allowOrigins: apigateway.Cors.ALL_ORIGINS,
        allowMethods: apigateway.Cors.ALL_METHODS,
        allowHeaders: ['Content-Type', 'X-Amz-Date', 'Authorization'],
      },
    });

    // /ingest endpoint
    const ingestResource = api.root.addResource('ingest');
    ingestResource.addMethod(
      'POST',
      new apigateway.LambdaIntegration(this.dataIngestionLambda)
    );

    // /transform endpoint
    const transformResource = api.root.addResource('transform');
    transformResource.addMethod(
      'POST',
      new apigateway.LambdaIntegration(this.dataTransformationLambda)
    );

    // /reports endpoint
    const reportsResource = api.root.addResource('reports');
    reportsResource.addMethod(
      'GET',
      new apigateway.LambdaIntegration(this.reportGenerationLambda)
    );

    return api;
  }

  /**
   * Setup S3 event notifications to trigger Lambda functions
   */
  private setupS3EventTriggers(): void {
    // Trigger data transformation when files are uploaded to raw bucket
    this.rawDataBucket.addEventNotification(
      s3.EventType.OBJECT_CREATED,
      new s3Notifications.LambdaDestination(this.dataTransformationLambda),
      {
        prefix: 'uploads/',
        suffix: '.csv',
      }
    );
  }

  /**
   * Setup scheduled processing with EventBridge
   */
  private setupScheduledProcessing(): void {
    // Daily report generation at 2 AM UTC
    const dailyRule = new events.Rule(this, 'DailyReportRule', {
      schedule: events.Schedule.cron({
        hour: '2',
        minute: '0',
        month: '*',
        weekDay: '*',
        year: '*',
      }),
      description: 'Trigger daily report generation',
    });

    dailyRule.addTarget(new targets.LambdaFunction(this.reportGenerationLambda));

    // Hourly data transformation for streaming validation
    const hourlyRule = new events.Rule(this, 'HourlyTransformRule', {
      schedule: events.Schedule.rate(cdk.Duration.hours(1)),
      description: 'Trigger hourly data validation',
    });

    hourlyRule.addTarget(new targets.LambdaFunction(this.dataTransformationLambda));
  }

  /**
   * Export stack outputs
   */
  private createOutputs(): void {
    new cdk.CfnOutput(this, 'RawDataBucketName', {
      value: this.rawDataBucket.bucketName,
      description: 'S3 bucket for raw data uploads',
      exportName: `${this.stackName}-raw-bucket`,
    });

    new cdk.CfnOutput(this, 'ProcessedDataBucketName', {
      value: this.processedDataBucket.bucketName,
      description: 'S3 bucket for processed data',
      exportName: `${this.stackName}-processed-bucket`,
    });

    new cdk.CfnOutput(this, 'MetricsTableName', {
      value: this.metricsTable.tableName,
      description: 'DynamoDB table for metrics',
      exportName: `${this.stackName}-metrics-table`,
    });

    new cdk.CfnOutput(this, 'ApiEndpoint', {
      value: this.api.url || '',
      description: 'API Gateway endpoint URL',
      exportName: `${this.stackName}-api-endpoint`,
    });
  }
}

#!/usr/bin/env node
import * as cdk from 'aws-cdk-lib';
import { DataPipelineStack } from '../lib/data-pipeline-stack';
import { MonitoringStack } from '../lib/monitoring-stack';

const app = new cdk.App();
const environment = app.node.tryGetContext('environment') || 'dev';
const projectName = app.node.tryGetContext('projectName') || 'data-pipeline';

const commonProps = {
  env: {
    account: process.env.CDK_DEFAULT_ACCOUNT,
    region: process.env.CDK_DEFAULT_REGION || 'us-east-1',
  },
  tags: app.node.tryGetContext('tags') || {},
};

// Main data pipeline stack
const pipelineStack = new DataPipelineStack(
  app,
  `${projectName}-stack-${environment}`,
  {
    ...commonProps,
    stackName: `${projectName}-${environment}`,
    description: `AWS Serverless Data Pipeline - ${environment} environment`,
    environment,
    projectName,
  }
);

// Monitoring and observability stack
new MonitoringStack(
  app,
  `${projectName}-monitoring-${environment}`,
  {
    ...commonProps,
    stackName: `${projectName}-monitoring-${environment}`,
    description: `Monitoring and Alerting for Data Pipeline - ${environment}`,
    dataStack: pipelineStack,
  }
);

// Tag all resources
cdk.Tags.of(app).add('project', projectName);
cdk.Tags.of(app).add('environment', environment);

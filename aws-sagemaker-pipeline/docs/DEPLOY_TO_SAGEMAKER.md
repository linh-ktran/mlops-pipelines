# Deploying to SageMaker

Quick reference for deploying the `mlops-serving-starter` endpoint by hand with the helper scripts. For a repeatable setup, use Terraform instead (`infra/terraform/`).

Replace every `<PLACEHOLDER>` with your own value.

## Prerequisites

- AWS CLI configured for the target account (`aws sts get-caller-identity` works)
- Docker and `uv` installed
- A trained model in `mlruns/` (`make generate-data && make train`)
- An ECR repository, an S3 bucket for the model artifact, and a SageMaker execution role that can pull from ECR and read that bucket

## Variables

```bash
export AWS_PROFILE=<PROFILE>
export AWS_REGION=<REGION>
export ACCOUNT_ID=<ACCOUNT_ID>
export ECR_REPO=$ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/mlops-serving-starter
export MODEL_S3_URI=s3://<BUCKET>/mlflow/mlops-serving-starter/model.tar.gz
export ROLE_ARN=arn:aws:iam::$ACCOUNT_ID:role/<SAGEMAKER_EXECUTION_ROLE>
export ENDPOINT=mlops-serving-starter-endpoint
```

## Steps

### 1. Log in to ECR

```bash
aws ecr get-login-password --region $AWS_REGION | \
  docker login --username AWS --password-stdin $ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com
```

### 2. Build and push the image

Build from the **repository root**: the image needs the `shared/` package.

```bash
docker build -t mlops-serving-starter -f aws-sagemaker-pipeline/docker/Dockerfile.sagemaker .
docker tag mlops-serving-starter:latest $ECR_REPO:latest
docker push $ECR_REPO:latest
```

### 3. Package and upload the model

```bash
cd aws-sagemaker-pipeline
make package-model MODEL_URI="runs:/<RUN_ID>/model"
aws s3 cp artifacts/model.tar.gz $MODEL_S3_URI
```

### 4. Preview, then deploy

`sagemaker-plan` is a dry run; `sagemaker-apply` creates or updates the endpoint (it costs money).

```bash
make sagemaker-plan  IMAGE_URI=$ECR_REPO:latest MODEL_DATA_URL=$MODEL_S3_URI EXECUTION_ROLE_ARN=$ROLE_ARN AWS_REGION=$AWS_REGION
make sagemaker-apply IMAGE_URI=$ECR_REPO:latest MODEL_DATA_URL=$MODEL_S3_URI EXECUTION_ROLE_ARN=$ROLE_ARN AWS_REGION=$AWS_REGION
```

### 5. Wait for `InService` (a few minutes)

```bash
aws sagemaker describe-endpoint --endpoint-name $ENDPOINT --region $AWS_REGION \
  --query 'EndpointStatus' --output text
```

### 6. Test the endpoint

```bash
echo '{"records":[{"afrr_capacity_price_up_lag_1_h1":25.3,"afrr_capacity_price_up_lag_2_h1":24.1,"afrr_capacity_price_up_lag_3_h1":23.5,"afrr_capacity_price_up_lag_7_h1":22.0,"afrr_capacity_price_up_lag_14_h1":21.5,"afrr_capacity_price_up_lag_28_h1":20.0,"rolling_mean_7":23.4,"rolling_min_7":18.2,"rolling_max_7":30.1,"fcr_price_symmetric":15.0,"consumption_forecast":52000,"gas_price_forecast":32.5,"spot_price_forecast":55.0,"solar_forecast":2500,"wind_onshore_forecast":2100,"wind_offshore_forecast":900,"holiday_status":0,"weekend_status":0}]}' > /tmp/payload.json

aws sagemaker-runtime invoke-endpoint --endpoint-name $ENDPOINT --region $AWS_REGION \
  --content-type application/json --body fileb:///tmp/payload.json /tmp/response.json && cat /tmp/response.json
```

Expected: `{"predictions": [<float>]}`

## Clean up

A real-time endpoint bills for as long as it exists, even when idle. Delete it when you are done testing:

```bash
aws sagemaker delete-endpoint        --endpoint-name $ENDPOINT --region $AWS_REGION
aws sagemaker delete-endpoint-config --endpoint-config-name ${ENDPOINT}-config --region $AWS_REGION
aws sagemaker delete-model           --model-name ${ENDPOINT}-model --region $AWS_REGION
```

The Terraform setup defaults to a serverless endpoint, which avoids idle cost.

## Troubleshooting

| Error | Cause | Fix |
|-------|-------|-----|
| `BatchGetImage permission` | Execution role cannot pull the ECR image | Grant the role ECR read access |
| `Could not access model data at s3://...` | Role has no access to the bucket | Grant `s3:GetObject` on the model bucket |
| `ping health check failed` | Container crashes or does not serve on port 8080 | Check `docker/serve` uses the virtualenv's Python interpreter |
| `InvalidClientTokenId` | Expired credentials | Refresh your AWS credentials |
| `iam:PassRole` denied | Your identity cannot pass the execution role | Allow `iam:PassRole` for that role |
| `Distribution not found at ../shared` | Docker build context is not the repo root | Run `docker build` from the repository root |

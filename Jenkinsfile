pipeline {
  agent any
  environment {
    REGION   = 'ap-southeast-2'
    REGISTRY = '071495506726.dkr.ecr.ap-southeast-2.amazonaws.com'
    IMAGE    = '071495506726.dkr.ecr.ap-southeast-2.amazonaws.com/auditpilot:latest'
    APP_ID   = 'i-06135f0292b7621d5'
  }
  stages {
    stage('Build') {
      steps { sh 'docker build -t $IMAGE .' }
    }
    stage('Push to ECR') {
      steps {
        sh '''
          aws ecr get-login-password --region $REGION | docker login --username AWS --password-stdin $REGISTRY
          docker push $IMAGE
        '''
      }
    }
    stage('Deploy') {
      steps {
        sh '''
          cat > params.json <<'EOP'
{"commands":[
"export HOME=/root",
"aws ecr get-login-password --region ap-southeast-2 | docker login --username AWS --password-stdin 071495506726.dkr.ecr.ap-southeast-2.amazonaws.com",
"docker pull 071495506726.dkr.ecr.ap-southeast-2.amazonaws.com/auditpilot:latest",
"docker rm -f auditpilot || true",
"docker run -d --name auditpilot --restart unless-stopped -p 8080:8080 -e GOOGLE_API_KEY=$(aws secretsmanager get-secret-value --secret-id auditpilot/gemini-api-key --region ap-southeast-2 --query SecretString --output text) 071495506726.dkr.ecr.ap-southeast-2.amazonaws.com/auditpilot:latest",
"docker ps"
]}
EOP
          CMD_ID=$(aws ssm send-command --region $REGION --instance-ids $APP_ID --document-name AWS-RunShellScript --parameters file://params.json --query Command.CommandId --output text)
          aws ssm wait command-executed --region $REGION --command-id $CMD_ID --instance-id $APP_ID
          aws ssm get-command-invocation --region $REGION --command-id $CMD_ID --instance-id $APP_ID --query StandardOutputContent --output text
        '''
      }
    }
  }
}

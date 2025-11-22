// Container App module
param name string
param location string
param containerAppsEnvId string
param containerImage string
param containerPort int
param environmentVariables array = []
param secrets array = []
param volumeMounts array = []
param volumes array = []
param cpu string = '0.5'
param memory string = '1.0Gi'
param minReplicas int = 0
param maxReplicas int = 3
param externalIngress bool = false

resource containerApp 'Microsoft.App/containerApps@2023-05-01' = {
  name: name
  location: location
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    managedEnvironmentId: containerAppsEnvId
    configuration: {
      ingress: externalIngress || containerPort > 0 ? {
        external: externalIngress
        targetPort: containerPort
        transport: 'http'
        allowInsecure: false
      } : null
      secrets: [for secret in secrets: {
        name: secret.name
        keyVaultUrl: secret.keyVaultUrl
        identity: secret.identity
      }]
      registries: []
    }
    template: {
      containers: [
        {
          name: name
          image: containerImage
          resources: {
            cpu: json(cpu)
            memory: memory
          }
          env: environmentVariables
          volumeMounts: volumeMounts
        }
      ]
      scale: {
        minReplicas: minReplicas
        maxReplicas: maxReplicas
        rules: containerPort > 0 ? [
          {
            name: 'http-scaling'
            http: {
              metadata: {
                concurrentRequests: '10'
              }
            }
          }
        ] : []
      }
      volumes: volumes
    }
  }
}

output id string = containerApp.id
output name string = containerApp.name
output fqdn string = externalIngress && containerPort > 0 ? containerApp.properties.configuration.ingress.fqdn : ''
output principalId string = containerApp.identity.principalId

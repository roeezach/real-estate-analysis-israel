// Event Hubs namespace and hubs module
param namespaceName string
param location string
param sku string = 'Standard'
param eventHubNames array

resource eventHubNamespace 'Microsoft.EventHub/namespaces@2022-10-01-preview' = {
  name: namespaceName
  location: location
  sku: {
    name: sku
    tier: sku
    capacity: 1
  }
  properties: {
    kafkaEnabled: true
    zoneRedundant: sku == 'Premium'
  }
}

resource eventHubs 'Microsoft.EventHub/namespaces/eventhubs@2022-10-01-preview' = [for name in eventHubNames: {
  parent: eventHubNamespace
  name: name
  properties: {
    messageRetentionInDays: 1
    partitionCount: 2
  }
}]

resource authRule 'Microsoft.EventHub/namespaces/authorizationRules@2022-10-01-preview' = {
  parent: eventHubNamespace
  name: 'RootManageSharedAccessKey'
  properties: {
    rights: [
      'Listen'
      'Send'
      'Manage'
    ]
  }
}

output id string = eventHubNamespace.id
output name string = eventHubNamespace.name
output kafkaEndpoint string = '${eventHubNamespace.name}.servicebus.windows.net:9093'
output authRuleName string = authRule.name

param location string
param storageAccountName string
param bindings array

resource account 'Microsoft.Storage/storageAccounts@2025-06-01' existing = {
  name: storageAccountName
}
resource service 'Microsoft.Storage/storageAccounts/blobServices@2025-06-01' existing = {
  parent: account
  name: 'default'
}

resource blobs 'Microsoft.Storage/storageAccounts/blobServices/containers@2025-06-01' = [for item in bindings: {
  parent: service
  name: item.name
  properties: item.blobProperties
}]
resource containers 'Microsoft.Discovery/storageContainers@2026-06-01' = [for item in bindings: {
  name: item.name
  location: location
  tags: item.tags
  properties: item.containerProperties
}]
resource assets 'Microsoft.Discovery/storageContainers/storageAssets@2026-06-01' = [for (item, i) in bindings: {
  parent: containers[i]
  name: item.assetName
  location: location
  tags: item.tags
  properties: item.assetProperties
  dependsOn: [blobs]
}]

var blobIds = [for (item, i) in bindings: blobs[i].id]
var containerIds = [for (item, i) in bindings: containers[i].id]
var assetIds = [for (item, i) in bindings: assets[i].id]
output resourceIds array = concat(blobIds, containerIds, assetIds)

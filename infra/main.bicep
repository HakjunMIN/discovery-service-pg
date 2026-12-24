targetScope = 'resourceGroup'

param location string
param workspaceName string
param storageAccountName string
param storageBindings array
param projectDefinitions array
param toolDefinition object
param bookshelfDefinition object

module storage 'storage.bicep' = {
  name: 'discovery-storage'
  params: {
    location: location
    storageAccountName: storageAccountName
    bindings: storageBindings
  }
}

module projects 'projects.bicep' = {
  name: 'discovery-projects'
  params: {
    location: location
    workspaceName: workspaceName
    definitions: projectDefinitions
  }
  dependsOn: [storage]
}

resource tool 'Microsoft.Discovery/tools@2026-06-01' = {
  name: toolDefinition.name
  location: location
  tags: toolDefinition.tags
  properties: toolDefinition.properties
}

module bookshelf 'bookshelf.bicep' = {
  name: 'discovery-bookshelf'
  params: {
    location: location
    definition: bookshelfDefinition
  }
}

output resourceIds array = concat(storage.outputs.resourceIds, projects.outputs.resourceIds, [
  tool.id
  bookshelf.outputs.resourceId
])

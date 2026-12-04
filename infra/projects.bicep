param location string
param workspaceName string
param definitions array

resource workspace 'Microsoft.Discovery/workspaces@2026-06-01' existing = {
  name: workspaceName
}

resource projects 'Microsoft.Discovery/workspaces/projects@2026-06-01' = [for item in definitions: {
  parent: workspace
  name: item.name
  location: location
  tags: item.tags
  properties: item.properties
}]

output resourceIds array = [for (item, i) in definitions: projects[i].id]

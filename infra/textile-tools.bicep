targetScope = 'resourceGroup'

@description('Discovery control-plane region, not the compute pool region.')
param homeRegion string

@description('Reviewed BO, statistics and LAMMPS definitions from discovery_lab.textile --render-tool.')
@minLength(3)
@maxLength(3)
param tools array

resource definitions 'Microsoft.Discovery/tools@2026-06-01' = [
  for tool in tools: {
    name: tool.name
    location: homeRegion
    properties: {
      definitionContent: tool.properties.definitionContent
      version: tool.properties.version
    }
  }
]

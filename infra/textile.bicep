targetScope = 'resourceGroup'

param homeRegion string
param workloadRegion string
param vnetName string
param identityName string
param supercomputerName string
param bookshelfName string
@allowed(['Disabled', 'Enabled'])
param bookshelfPublicNetworkAccess string = 'Disabled'
param searchSubnetName string = 'searchSubnet'
param privateSubnetName string = 'privateEndpointSubnet'
param poolSubnetName string = 'supercomputerNodepoolSubnet'

resource vnet 'Microsoft.Network/virtualNetworks@2024-05-01' existing = {
  name: vnetName
}

resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2024-11-30' existing = {
  name: identityName
}

resource supercomputer 'Microsoft.Discovery/supercomputers@2026-06-01' existing = {
  name: supercomputerName
}

resource indexPool 'Microsoft.Discovery/supercomputers/nodePools@2026-06-01' = {
  parent: supercomputer
  name: 'indexcpu'
  location: homeRegion
  properties: {
    subnetId: '${vnet.id}/subnets/${poolSubnetName}'
    vmSize: 'Standard_D48s_v6'
    minNodeCount: 0
    maxNodeCount: 1
    scaleSetPriority: 'Regular'
  }
}

resource bookshelf 'Microsoft.Discovery/bookshelves@2026-06-01' = {
  name: bookshelfName
  location: homeRegion
  tags: {
    indexSize: 'small'
    'discovery.overridemrgregion': workloadRegion
  }
  properties: {
    publicNetworkAccess: bookshelfPublicNetworkAccess
    customerManagedKeys: 'Disabled'
    privateEndpointSubnetId: '${vnet.id}/subnets/${privateSubnetName}'
    searchSubnetId: '${vnet.id}/subnets/${searchSubnetName}'
    workloadIdentities: {
      '${identity.id}': {}
    }
  }
}

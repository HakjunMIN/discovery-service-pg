targetScope = 'resourceGroup'

param workloadRegion string
param vnetName string
param poolSubnetName string = 'supercomputerNodepoolSubnet'
param registryName string
@description('One approved public IPv4 address without a prefix. The compute subnet must already have the Microsoft.ContainerRegistry service endpoint.')
@minLength(7)
@maxLength(15)
param publisherIpv4 string

@description('Optional second approved publisher IPv4 without a prefix. Defaults to the primary address to keep a single rule.')
@minLength(7)
@maxLength(15)
param secondaryPublisherIpv4 string = publisherIpv4

@description('Optional third approved publisher IPv4 without a prefix. Omit when only one or two addresses are approved.')
@minLength(7)
@maxLength(15)
param tertiaryPublisherIpv4 string = publisherIpv4

var publisherAddresses = union([publisherIpv4], [secondaryPublisherIpv4], [tertiaryPublisherIpv4])

resource vnet 'Microsoft.Network/virtualNetworks@2024-05-01' existing = {
  name: vnetName
}

resource registry 'Microsoft.ContainerRegistry/registries@2026-11-01' = {
  name: registryName
  location: workloadRegion
  sku: { name: 'Premium' }
  properties: {
    adminUserEnabled: false
    anonymousPullEnabled: false
    roleAssignmentMode: 'LegacyRegistryPermissions'
    publicNetworkAccess: 'Enabled'
    networkRuleBypassOptions: 'None'
    networkRuleBypassAllowedForTasks: false
    dataEndpointEnabled: false
    encryption: {
      status: 'disabled'
    }
    endpointProtocol: 'IPv4'
    regionalEndpoints: 'Disabled'
    zoneRedundancy: 'Disabled'
    policies: {
      azureADAuthenticationAsArmPolicy: {
        status: 'enabled'
      }
      exportPolicy: {
        status: 'enabled'
      }
      quarantinePolicy: {
        status: 'disabled'
      }
      retentionPolicy: {
        days: 7
        status: 'disabled'
      }
      trustPolicy: {
        status: 'disabled'
        type: 'Notary'
      }
    }
    networkRuleSet: {
      defaultAction: 'Deny'
      ipRules: [for ip in publisherAddresses: {
        action: 'Allow'
        value: parseCidr('${ip}/32').network
      }]
      virtualNetworkRules: [
        {
          action: 'Allow'
          virtualNetworkSubnetResourceId: '${vnet.id}/subnets/${poolSubnetName}'
        }
      ]
    }
  }
}

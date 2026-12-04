param location string
param definition object

resource bookshelf 'Microsoft.Discovery/bookshelves@2026-06-01' = {
  name: definition.name
  location: location
  tags: union(definition.tags, { indexSize: 'small' })
  properties: definition.properties
}

output resourceId string = bookshelf.id

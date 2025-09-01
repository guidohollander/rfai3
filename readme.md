#Create a collection in Qdrant (once)
http://qdrant:6333/collections/lab_scopes

body
{
  "vectors": {
    "size": 768,
    "distance": "Cosine"
  }
}

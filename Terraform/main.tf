resource "kubernetes_namespace" "notificacoes" {
  metadata {
    name = "notificacoes"
  }
}

resource "kubernetes_secret" "db_secret" {
  metadata {
    name      = "db-secret"
    namespace = kubernetes_namespace.notificacoes.metadata[0].name
  }

  data = {
    POSTGRES_DB       = "notifdb"
    POSTGRES_USER     = "postgres"
    POSTGRES_PASSWORD = "postgres"
  }

  type = "Opaque"
}
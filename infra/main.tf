resource "kubernetes_namespace" "netdrift" {
  metadata {
    name = "netdrift"
    labels = {
      "app.kubernetes.io/managed-by" = "terraform"
    }
  }
}

resource "helm_release" "netdrift_guard" {
  name      = "netdrift"
  namespace = kubernetes_namespace.netdrift.metadata[0].name
  chart     = "${path.module}/../charts/netdrift-guard"

  set {
    name  = "replicaCount"
    value = "1"
  }
}

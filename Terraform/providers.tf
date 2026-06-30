terraform {
  required_providers {
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 3.2"
    }
  }

  required_version = ">= 1.0"
}

provider "kubernetes" {
  config_path = "~/.kube/config"
}
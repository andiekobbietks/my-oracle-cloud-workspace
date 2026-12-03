variable "tenancy_ocid" {
  description = "OCI tenancy OCID"
  type        = string
}

variable "compartment_id" {
  description = "OCI compartment OCID where read-only inventory or explicitly reviewed resources are scoped"
  type        = string
}

variable "region" {
  description = "OCI home region. Zero-spend governance is scoped to UK South (London)."
  type        = string
  default     = "uk-london-1"

  validation {
    condition     = var.region == "uk-london-1"
    error_message = "This deployment policy only permits the verified home region uk-london-1."
  }
}

variable "vcn_cidr" {
  description = "CIDR block for the VCN."
  type        = string
  default     = "10.0.0.0/16"
}

variable "subnet_cidr" {
  description = "CIDR block for a subnet."
  type        = string
  default     = "10.0.1.0/24"
}

variable "vcn_display_name" {
  description = "Human-friendly VCN display name."
  type        = string
  default     = "bootstrap-vcn"
}

variable "subnet_display_name" {
  description = "Human-friendly subnet display name."
  type        = string
  default     = "bootstrap-subnet"
}

variable "vault_display_name" {
  description = "Human-friendly vault display name. Vault provisioning is not enabled by the zero-spend policy."
  type        = string
  default     = "bootstrap-vault"
}

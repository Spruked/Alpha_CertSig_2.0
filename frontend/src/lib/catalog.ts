export const siteUrl = 'https://alphacertsig.com'
export const catalog = [
  {
    "path": "/operators",
    "title": "Become an operator",
    "description": "Apply to become an approved Alpha CertSig Elite commercial operator."
  },
  {
    "path": "/operators/founding-50",
    "title": "Founding 50",
    "description": "The initial fifty-position operator program and proposed cash purchase benefits."
  },
  {
    "path": "/operators/qualifications",
    "title": "Operator qualifications",
    "description": "Identity, business integrity and operational qualification requirements."
  },
  {
    "path": "/licensing",
    "title": "Licensing",
    "description": "Proposed Alpha CertSig Elite license scopes and commercial authority."
  },
  {
    "path": "/operator-pricing",
    "title": "Operator pricing",
    "description": "Founding, standard cash and financing acquisition options."
  },
  {
    "path": "/financing",
    "title": "Financing",
    "description": "Commercial installment terms, references, fees and approval."
  },
  {
    "path": "/payment-calculator",
    "title": "Payment calculator",
    "description": "Compare six-, twelve- and eighteen-month installment estimates."
  },
  {
    "path": "/certificates",
    "title": "Certificate products",
    "description": "Certificate products and optional privacy protection."
  },
  {
    "path": "/certificate-gallery",
    "title": "Certificate gallery",
    "description": "Qualified AXIOM specimen and design catalog."
  },
  {
    "path": "/assurance-levels",
    "title": "Assurance levels",
    "description": "Compare P0, P3, P5, P7, P11 and P13 evidence profiles."
  },
  {
    "path": "/certificate-pricing",
    "title": "Certificate pricing",
    "description": "Illustrative certificate service pricing, separate from software licensing."
  },
  {
    "path": "/axiom",
    "title": "AXIOM engine",
    "description": "The independent certificate rendering and cryptographic engine."
  },
  {
    "path": "/forensic-layers",
    "title": "Forensic layers",
    "description": "Separate artifact rendering and forensic evidence assurance."
  },
  {
    "path": "/encryption",
    "title": "Encryption and custody",
    "description": "Optional authenticated encryption and private evidence custody."
  },
  {
    "path": "/governance",
    "title": "Governance",
    "description": "Authority, verification and controlled issuance."
  },
  {
    "path": "/architecture",
    "title": "System architecture",
    "description": "Rendering, confidentiality, evidence and anchoring boundaries."
  },
  {
    "path": "/operator-manual",
    "title": "Operator manual",
    "description": "Controlled operator manual preview."
  },
  {
    "path": "/workflow",
    "title": "Operator workflow",
    "description": "From intake and approval to validation and delivery."
  },
  {
    "path": "/business-integrity",
    "title": "Business integrity",
    "description": "Operator conduct, customer confidentiality and honest representation."
  },
  {
    "path": "/faq",
    "title": "Frequently asked questions",
    "description": "Operator admission, licensing, financing and certification questions."
  },
  {
    "path": "/about",
    "title": "About Alpha CertSig Elite",
    "description": "Pro Prime Series AI LLC and Alpha CertSig Elite."
  },
  {
    "path": "/contact",
    "title": "Contact",
    "description": "Operator support and contact availability."
  },
  {
    "path": "/privacy",
    "title": "Privacy",
    "description": "Privacy notice status and information handling boundaries."
  },
  {
    "path": "/terms",
    "title": "Terms and conditions",
    "description": "Commercial terms status and restrictions."
  },
  {
    "path": "/refund-policy",
    "title": "Refund policy",
    "description": "Cancellation and refund policy status."
  },
  {
    "path": "/release-status",
    "title": "Release status",
    "description": "Currently qualified and unavailable capabilities."
  },
  {
    "path": "/studio",
    "title": "Operator demonstration studio",
    "description": "Controlled APEX_DOC demonstration only; no authoritative issuance or token minting."
  },
  {
    "path": "/account/register",
    "title": "Create account",
    "description": "Account registration service status."
  },
  {
    "path": "/account/login",
    "title": "Sign in",
    "description": "Secure operator account service status."
  }
] as const
export const publicPages = catalog.filter(p => !p.path.startsWith('/account/') && p.path !== '/studio')
export const findPage = (slug: string[]) => catalog.find(p => p.path === '/' + slug.join('/'))

# Operator admission and commercial financing specification

## Authority
Account verified → applicant profile → submitted → human qualification → approved / declined / waitlisted / information required → signed license and installment contract if needed → confirmed payment → onboarding → explicit operator activation. Separate financing approval from operator authorization. Account or payment never grants authority. Preserve immutable decision and agreement version records. No automated eligibility scoring.

Initial proposed operator program capacity 50. Founding paid-in-full discount and standard cash discount require approved amounts and allocation rules. Do not fabricate availability. Allocate seat atomically at approved transition, preserve capacity and audit event. No financing or operator activation until commercial terms and release gates are approved.

## Application
Legal identity, verified email, phone, address, business name and DBA, legal entity and registration where applicable, jurisdiction, intended customers/services, operating location, relevant experience, technical readiness, purchase method, disclosures. Financing applicants provide ten consented friend/relative/coworker references (name, relationship, acquaintance length, phone, optional email) and repayment-capacity information. References are not guarantors. No credit bureau inquiry. Human review with consistent lawful criteria. Limit data collection and retention.

## Financing calculation
Use integer USD cents, 25% minimum down computed on price only with ceiling to cent; 6/12/18 months total administrative charges $388/$688/$988; no periodic interest. Balance = price − down + fee; regular monthly payment = floor(balance cents / term), final payment = balance − regular payment × (term−1). Paid in full has no financing fee. Cash discounts, taxes and annualized disclosures pending approval. Recalculate on server using authoritative versioned price, never client-submitted prices. Quotes are nonbinding until approved.

## Agreement and launch gates
Separate commercial operator license and installment agreement. Preserve exact price, discount, down, charges, financed balance, monthly schedule, final payment, dates, parties, legal business purpose, approved prepayment and default/cure terms, cancellation/refunds, disclosures and signatures. Record agreement version, hash, timestamp, approval and receipt. No execution until reviewed for applicable commercial credit, fair lending, franchise/business opportunity, privacy and e-signature obligations. Fees are financing costs; do not advertise zero APR or free financing. No public PII or reference data.

## Account service
Static preview deliberately collects no credentials or PII. Native account service must use verified identity, server authorization, authenticated sessions, CSRF protection, durable data storage, restricted administrator access, encrypted sensitive data, retention policy, backup/recovery, rate limits and independent security tests. Private pages /account/dashboard, application, application-status, references, financing, agreements, payments, license, resources must not be statically exported with private data.

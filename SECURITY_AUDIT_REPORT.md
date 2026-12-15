# Security review

Fixed category name exposure across accounts. Production startup skips demo creation. The login page starts empty. Audit existing installations for previously created demo accounts and revoke their sessions. Registration no longer marks an unconfirmed email as verified. An email ownership verification flow remains outstanding.

SMTP now checks TLS certificates and omits addresses from delivery logs. Browser tokens remain in local storage. Restrict third-party scripts, review content security policy and test session revocation before launch. Confirm rate limits behind the actual proxy. Most API tests disable throttling.

npm audit --omit=dev reported zero known production advisories after updates. This excludes development tools and Python packages. No independent penetration test or comprehensive security certification was performed.

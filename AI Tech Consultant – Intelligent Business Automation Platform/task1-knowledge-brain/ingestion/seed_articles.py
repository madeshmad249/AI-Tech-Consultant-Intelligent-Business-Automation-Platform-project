from __future__ import annotations

# Realistic Brilliant Directories documentation seed pages used when offline_seed mode is explicitly requested
# or when external network access to support.brilliantdirectories.com is unavailable.
OFFLINE_SEED_ARTICLES: list[dict[str, str]] = [
    {
        "url": "https://support.brilliantdirectories.com/support/solutions/articles/12000038122-how-to-setup-search-results-and-sidebar-filters",
        "lastmod": "2026-10-15T10:00:00Z",
        "html": """
        <html><head><title>How to Set Up Search Results &amp; Sidebar Filters</title>
        <meta name="description" content="Configure member search results and sidebar filter widgets in Brilliant Directories."></head>
        <body><nav>Site Nav</nav><article>
        <h1>How to Set Up Search Results &amp; Sidebar Filters</h1>
        <p>Brilliant Directories provides built-in member and post search modules with customizable sidebar filter widgets.</p>
        <h2>Configuring Sidebar Search Widgets</h2>
        <ol>
          <li>Log in to the Admin Dashboard and navigate to Toolbox &gt; Sidebar Manager.</li>
          <li>Select the Member Search Results sidebar and drag in the Keyword Search, Category Filter, and Location Filter widgets.</li>
          <li>Click Save Changes and verify the live directory search page.</li>
        </ol>
        <figure>
          <img src="https://support.brilliantdirectories.com/helpdesk/attachments/sidebar-manager-filters.png" alt="Toolbox Sidebar Manager Filter Widgets" />
          <figcaption>Toolbox &gt; Sidebar Manager showing Member Search Filter widgets and Save Changes button.</figcaption>
        </figure>
        <h2>Supported Filter Parameters</h2>
        <table>
          <thead><tr><th>Filter Type</th><th>Native Support</th><th>Configuration Location</th></tr></thead>
          <tbody>
            <tr><td>Top &amp; Sub-Category Dropdowns</td><td>Native</td><td>My Content &gt; Edit Post Settings</td></tr>
            <tr><td>Google Maps Radius Search</td><td>Native (Requires API Key)</td><td>Settings &gt; General Settings &gt; Integrations</td></tr>
            <tr><td>Multi-Select Custom Field Facets</td><td>Add-On / Custom</td><td>Form Manager + Custom Widget</td></tr>
          </tbody>
        </table>
        </article><footer>Footer Links</footer></body></html>
        """,
    },
    {
        "url": "https://support.brilliantdirectories.com/support/solutions/articles/12000045110-configuring-payment-gateways-and-stripe",
        "lastmod": "2026-11-01T12:00:00Z",
        "html": """
        <html><head><title>Configuring Payment Gateways and Stripe</title></head>
        <body><article>
        <h1>Configuring Payment Gateways and Stripe</h1>
        <p>Brilliant Directories integrates natively with Stripe, PayPal Standard, Authorize.net, and 2Checkout for recurring membership billing and one-time lead purchases.</p>
        <h2>Connecting Your Stripe Account</h2>
        <ol>
          <li>Go to Finance &gt; Payment Settings in the Admin Panel.</li>
          <li>Select Stripe from the Active Payment Gateway dropdown.</li>
          <li>Enter your Stripe Publishable Key and Secret Key from your Stripe Dashboard.</li>
          <li>Enable Test Mode to verify checkout before switching to Live Mode.</li>
        </ol>
        <figure>
          <img src="https://support.brilliantdirectories.com/helpdesk/attachments/finance-payment-settings-stripe.png" alt="Finance Payment Settings Stripe Configuration" />
          <figcaption>Finance &gt; Payment Settings panel with Active Payment Gateway dropdown and API Key fields.</figcaption>
        </figure>
        <h2>Important Limitations</h2>
        <p>Split marketplace payouts (Stripe Connect multi-vendor automatic commission splitting) and custom regional local bank gateways outside the supported gateway list require custom webhook/API development.</p>
        </article></body></html>
        """,
    },
    {
        "url": "https://support.brilliantdirectories.com/support/solutions/articles/12000051200-customizing-mobile-responsive-design-settings",
        "lastmod": "2026-10-20T09:30:00Z",
        "html": """
        <html><head><title>Customizing Mobile &amp; Responsive Design Settings</title></head>
        <body><article>
        <h1>Customizing Mobile &amp; Responsive Design Settings</h1>
        <p>All Brilliant Directories websites use a Bootstrap-based responsive grid that adapts automatically to mobile phones and tablets.</p>
        <h2>Mobile Header and Menu Options</h2>
        <ol>
          <li>Navigate to Settings &gt; Design Settings &gt; Header Design.</li>
          <li>Configure Mobile Slide-Out Menu Toggle and Logo Scaling.</li>
          <li>Under Settings &gt; Design Settings &gt; Custom CSS/HEAD, add responsive media queries if custom breakpoint tweaks are needed.</li>
        </ol>
        <p>Note: Native iOS/Android mobile app wrappers are not built-in and require third-party webview wrappers or custom development.</p>
        </article></body></html>
        """,
    },
    {
        "url": "https://support.brilliantdirectories.com/support/solutions/articles/12000060415-automated-email-templates-and-order-notifications",
        "lastmod": "2026-10-25T14:00:00Z",
        "html": """
        <html><head><title>Automated Email Templates and Order Notifications</title></head>
        <body><article>
        <h1>Automated Email Templates and Order Notifications</h1>
        <p>Customize transactional emails sent on member signup, invoice payment, password reset, and lead purchase.</p>
        <h2>Editing Transactional Email Templates</h2>
        <ol>
          <li>Open Emails &gt; Email Templates in the Admin Dashboard.</li>
          <li>Search for the template such as welcome-basic or member-invoice-paid.</li>
          <li>Use merge variables like %full_name%, %invoice_id%, and %website_name%.</li>
          <li>Click Save Template and send a test email from Emails &gt; Compose Email.</li>
        </ol>
        <h2>WhatsApp and SMS Alerts</h2>
        <p>Built-in notifications support SMTP email delivery. SMS or WhatsApp order alerts require external webhook automation such as Zapier, Make, or Twilio API integration.</p>
        </article></body></html>
        """,
    },
    {
        "url": "https://support.brilliantdirectories.com/support/solutions/articles/12000062901-connecting-custom-domain-and-ssl-certificate",
        "lastmod": "2026-11-05T08:15:00Z",
        "html": """
        <html><head><title>Connecting a Custom Domain and SSL Certificate</title></head>
        <body><article>
        <h1>Connecting a Custom Domain and SSL Certificate</h1>
        <p>Point your custom domain to Brilliant Directories using DNS A records or CNAME records and enable free Auto-SSL.</p>
        <h2>DNS Configuration Steps</h2>
        <ol>
          <li>Navigate to Settings &gt; Domain Manager in your Admin Dashboard.</li>
          <li>Update your domain registrar A Record to your Brilliant Directories server IP address.</li>
          <li>Set the www CNAME record to point to your root domain.</li>
          <li>Click Verify DNS and click Enable SSL Certificate once propagation completes (typically 1-24 hours).</li>
        </ol>
        <figure>
          <img src="https://support.brilliantdirectories.com/helpdesk/attachments/domain-manager-ssl.png" alt="Settings Domain Manager Verify DNS and Enable SSL" />
          <figcaption>Domain Manager screen displaying Server IP, Verify DNS button, and SSL status toggle.</figcaption>
        </figure>
        </article></body></html>
        """,
    },
    {
        "url": "https://support.brilliantdirectories.com/support/solutions/articles/12000064300-troubleshooting-google-maps-not-loading",
        "lastmod": "2026-11-10T11:00:00Z",
        "html": """
        <html><head><title>Troubleshooting Google Maps Not Loading or Geocoding Errors</title></head>
        <body><article>
        <h1>Troubleshooting Google Maps Not Loading or Geocoding Errors</h1>
        <p>If location search or maps show an error or fail to load, the Google Maps API key billing or API restrictions are usually misconfigured.</p>
        <h2>Resolution Checklist</h2>
        <ol>
          <li>Confirm Billing is enabled in your Google Cloud Console project.</li>
          <li>Verify these 4 APIs are enabled: Maps JavaScript API, Places API, Geocoding API, and Maps Static API.</li>
          <li>Check HTTP referrer restrictions include both https://yourdomain.com/* and https://www.yourdomain.com/*.</li>
          <li>Re-save the API key in Settings &gt; General Settings &gt; Integrations &gt; Google Maps API Key.</li>
        </ol>
        </article></body></html>
        """,
    },
    {
        "url": "https://support.brilliantdirectories.com/support/solutions/articles/12000070112-managing-membership-plans-and-billing-cycles",
        "lastmod": "2026-11-12T16:45:00Z",
        "html": """
        <html><head><title>Managing Membership Plans and Billing Cycles</title></head>
        <body><article>
        <h1>Managing Membership Plans and Billing Cycles</h1>
        <p>Create free, monthly, quarterly, or annual membership plans with granular feature permissions under Finance &gt; Membership Plans.</p>
        <h2>Configuring Pricing and Sign-Up Settings</h2>
        <ol>
          <li>Go to Finance &gt; Membership Plans and click Edit on a plan.</li>
          <li>Under the Sign-Ups &amp; Pricing tab, set Account Type (Free or Paid), Recurring Price, and Free Trial Days.</li>
          <li>Under Post Publishing, choose which post types (Events, Coupons, Products, Classifieds) this plan can publish.</li>
        </ol>
        </article></body></html>
        """,
    },
    {
        "url": "https://support.brilliantdirectories.com/support/solutions/articles/12000075200-exporting-and-importing-member-csv-files",
        "lastmod": "2026-11-15T10:20:00Z",
        "html": """
        <html><head><title>Exporting and Importing Member CSV Files</title></head>
        <body><article>
        <h1>Exporting and Importing Member CSV Files</h1>
        <p>Bulk import member directories using UTF-8 CSV templates under Members &gt; Import Members.</p>
        <h2>Import Steps</h2>
        <ol>
          <li>Download the sample CSV template from Members &gt; Import Members.</li>
          <li>Map required columns: email, subscription_id, first_name, last_name, company.</li>
          <li>Upload the UTF-8 CSV file and run Geocode Addresses if location search is enabled.</li>
        </ol>
        <p>Note: Passwords cannot be imported in plaintext for security; imported members receive a welcome email or password-reset link.</p>
        </article></body></html>
        """,
    },
    {
        "url": "https://support.brilliantdirectories.com/support/solutions/articles/12000080100-webhooks-and-zapier-api-integrations",
        "lastmod": "2026-11-18T09:00:00Z",
        "html": """
        <html><head><title>Webhooks and Zapier / REST API Integrations</title></head>
        <body><article>
        <h1>Webhooks and Zapier / REST API Integrations</h1>
        <p>Brilliant Directories provides outgoing Webhooks and a REST API under Developer Hub &gt; Webhooks and API Keys.</p>
        <h2>Supported Webhook Events</h2>
        <ul>
          <li>Member Sign Up (Free or Paid)</li>
          <li>Contact Form / Lead Submission</li>
          <li>Post Published or Updated</li>
          <li>Subscription Upgraded or Cancelled</li>
        </ul>
        <p>Outbound webhooks send JSON payloads to external endpoints such as Zapier, Make, or custom middleware.</p>
        </article></body></html>
        """,
    },
    {
        "url": "https://support.brilliantdirectories.com/support/solutions/articles/12000084500-checkout-flow-and-digital-product-orders",
        "lastmod": "2026-11-22T13:10:00Z",
        "html": """
        <html><head><title>Checkout Flow, Shopping Cart, and Order Tracking</title></head>
        <body><article>
        <h1>Checkout Flow, Shopping Cart, and Order Tracking</h1>
        <p>Members can sell products or paid listings using the Digital Products / E-Commerce Cart add-on, which supports cart checkout and Stripe/PayPal payment capture.</p>
        <h2>Current E-Commerce Capabilities</h2>
        <table>
          <thead><tr><th>Capability</th><th>Status</th><th>Details</th></tr></thead>
          <tbody>
            <tr><td>Single-page Membership &amp; Product Checkout</td><td>Supported</td><td>Handled via Finance &gt; Payment Settings</td></tr>
            <tr><td>Promo / Coupon Codes</td><td>Supported</td><td>Finance &gt; Coupon Codes add-on</td></tr>
            <tr><td>Multi-vendor Shipping Rate Calculator</td><td>Not Native</td><td>Requires third-party shipping API integration</td></tr>
          </tbody>
        </table>
        </article></body></html>
        """,
    },
    {
        "url": "https://support.brilliantdirectories.com/support/solutions/articles/12000088100-website-search-seo-and-keyword-indexing",
        "lastmod": "2026-11-25T15:00:00Z",
        "html": """
        <html><head><title>Website Search Indexing, Pretty URLs, and SEO Settings</title></head>
        <body><article>
        <h1>Website Search Indexing, Pretty URLs, and SEO Settings</h1>
        <p>Improve directory search accuracy and Google SEO with Pretty URL routing, search priority weighting, and XML sitemaps.</p>
        <h2>Improving Search Relevance</h2>
        <ol>
          <li>Go to Settings &gt; Advanced Settings and adjust search_results_order_by_priority.</li>
          <li>Enable Searchable Custom Fields in Form Manager for product attributes.</li>
          <li>Submit your generated /sitemap.xml to Google Search Console under Settings &gt; Sitemap Generator.</li>
        </ol>
        </article></body></html>
        """,
    },
    {
        "url": "https://support.brilliantdirectories.com/support/solutions/articles/12000091000-canceling-or-refunding-member-invoices",
        "lastmod": "2026-11-28T11:45:00Z",
        "html": """
        <html><head><title>Canceling Subscriptions and Issuing Refunds in Finance</title></head>
        <body><article>
        <h1>Canceling Subscriptions and Issuing Refunds in Finance</h1>
        <p>Site administrators can cancel recurring member subscriptions and process refunds directly through Finance &gt; Transaction History.</p>
        <h2>Refunding a Transaction</h2>
        <ol>
          <li>Navigate to Finance &gt; Transaction History.</li>
          <li>Locate the paid invoice and click Actions &gt; Refund Payment.</li>
          <li>Confirm the refund amount; Stripe and PayPal process refunds within 5-10 business days.</li>
        </ol>
        <p>Policy note: Refund eligibility depends on each site owner's Terms of Service; support agents must obtain billing approval before confirming a refund.</p>
        </article></body></html>
        """,
    },
]

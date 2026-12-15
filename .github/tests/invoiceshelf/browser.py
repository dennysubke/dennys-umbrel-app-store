"""Set up a disposable company and verify invoice PDFs through Umbrel HTTPS."""
from pathlib import Path
import secrets
import sys

from playwright.sync_api import expect, sync_playwright


domain, phase, folder = sys.argv[1:]
base = f'https://{domain}'
origin = f'{base}:18285'
first = phase == 'install'
secret_file = Path(folder) / 'secret'
if first:
    secret_file.write_text(secrets.token_hex(18))
password = secret_file.read_text()
email = 'owner@example.com'
expect.set_options(timeout=30000)


def click(label):
    pg.get_by_role('button', name=label, exact=True).click()


def setup():
    pg.wait_for_url(origin + '/installation')
    click('Continue')
    expect(pg.get_by_text('System Requirements', exact=True)).to_be_visible()
    click('Continue')
    expect(pg.get_by_text('storage/framework/', exact=True)).to_be_visible()
    click('Continue')
    expect(pg.locator('input[type=text]').first).to_have_value(origin)
    expect(pg.locator('input[type=text]').last).to_have_value('/var/www/html/storage/app/database.sqlite')
    click('Save & Continue')
    expect(pg.get_by_text('Domain Verification', exact=True)).to_be_visible()
    expect(pg.locator('input[type=text]').first).to_have_value(domain + ':18285')
    click('Verify Now')
    expect(pg.get_by_text('Mail Configuration', exact=True)).to_be_visible()
    pg.locator('input[name=name]').fill('Example Studio')
    pg.locator('input:visible').last.fill('billing@example.com')
    click('Save')
    expect(pg.get_by_text('Account Information', exact=True)).to_be_visible()
    pg.locator('input[name=name]').fill('Example Owner')
    pg.locator('input[name=email]').fill(email)
    pg.locator('input[name=password]').fill(password)
    pg.locator('input[name=confirm_password]').fill(password)
    click('Save & Continue')
    expect(pg.get_by_text('Company Information', exact=True)).to_be_visible()
    pg.locator('input[name=name]').fill('Example Studio')
    expect(pg.get_by_text('United States', exact=True).first).to_be_visible()
    click('Save & Continue')
    expect(pg.get_by_text('Company Preferences', exact=True)).to_be_visible()
    pg.locator('input:visible').first.fill('Euro')
    pg.get_by_text('EUR - Euro', exact=True).first.click()
    click('Save & Continue')
    click('Ok')


def api(path, data=None):
    status, result = pg.evaluate("""async ([path, data]) => {
        const token = document.cookie.split('; ').find(s => s.startsWith('XSRF-TOKEN='))
        const headers = { 'Accept': 'application/json', 'X-Requested-With': 'XMLHttpRequest',
            'X-XSRF-TOKEN': decodeURIComponent(token.slice(11)), 'Content-Type': 'application/json' }
        const res = await fetch('/api/v1/' + path, {headers, method: data ? 'POST' : 'GET',
            body: data ? JSON.stringify(data) : null})
        return [res.status, await res.json()]
    }""", [path, data])
    assert 200 <= status < 300, (path, status, result.get('message'))
    return result.get('data', result)


def new_invoice(customer, number, date, due, title, amount, template="invoice1"):
    return api('invoices', dict(
        invoice_number=number, invoice_date=date, due_date=due,
        customer_id=customer['id'], currency_id=customer['currency_id'], exchange_rate=1,
        discount=0, discount_type='fixed', discount_val=0, tax=0, sub_total=amount, total=amount,
        template_name=template, items=[dict(name=title, quantity=1, price=amount, total=amount,
        discount=0, discount_val=0, discount_type='fixed', tax=0)]))


def pay(invoice, number, date, amount):
    return api('payments', dict(payment_date=date, customer_id=invoice['customer_id'],
               currency_id=invoice['currency_id'], amount=amount, payment_number=number,
               invoice_id=invoice['id'], exchange_rate=1, payment_method_id=1))


def verify_pdf(url):
    assert url.startswith(origin + '/')
    response = ctx.request.get(url)
    assert response.status == 200 and response.headers['content-type'].startswith('application/pdf')
    doc = response.body()
    assert doc.startswith(b'%PDF-') and doc.rstrip().endswith(b'%%EOF') and len(doc) > 5000


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=['--no-proxy-server'])
    ctx = browser.new_context(base_url=origin, locale='en-US', viewport={'width': 1490, 'height': 900})
    assert ctx.request.get('/up', max_redirects=0).status in (302, 303, 307, 308, 401, 403)
    assert ctx.request.post(base + '/trpc/user.login', data={'password': sys.stdin.read().strip()},
                            headers={'Origin': base}).ok
    assert ctx.request.get('/up').ok
    pg = ctx.new_page()
    pg.goto('/', wait_until='domcontentloaded')
    if first:
        setup()
    else:
        pg.locator('#loginForm input[name=email]').fill(email)
        pg.locator('#loginForm input[name=password]').fill(password)
        click('Login')
    pg.wait_for_url(origin + '/admin/dashboard')
    expect(pg.get_by_text('Sales & Expenses', exact=True)).to_be_visible()
    assert any(c['name'] == '__Host-denny-invoiceshelf' and c['secure'] and c['httpOnly']
               for c in ctx.cookies())
    print('HTTPS dashboard ready', phase, flush=True)
    if first:
        eur = next(c['id'] for c in api('currencies') if c['code'] == 'EUR')
        client = api('customers', dict(name='Example Customer', currency_id=eur))
        invoice = new_invoice(client, 'INV-00001', '2026-03-10', '2026-03-24', 'Design', 24000)
        payment = pay(invoice, 'PAY-00001', '2026-03-15', 8500)
        verify_pdf(payment['payment_pdf_url'])
    row = api('invoices')[0]
    assert row['invoice_number'] == 'INV-00001' and row['paid_status'] == 'PARTIALLY_PAID'
    assert int(row['total']) == 24000 and int(row['due_amount']) == 15500
    verify_pdf(row['invoice_pdf_url'])
    pg.goto('/admin/invoices', wait_until='domcontentloaded')
    expect(pg.get_by_text('INV-00001', exact=True)).to_be_visible()
    print('Invoice, balance and PDF verified', phase, flush=True)
    browser.close()

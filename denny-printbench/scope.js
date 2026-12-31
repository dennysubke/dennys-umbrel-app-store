// Only pass this library's own cookies to PrintBench.
const prefix = '__Host-printbench-';
function incoming(r) {
    return (r.headersIn.Cookie || '').split(';').map(v => v.trim())
        .filter(v => v.startsWith(prefix)).map(v => v.slice(prefix.length)).join('; ');
}
function outgoing(r) {
    const cookies = r.headersOut['Set-Cookie'];
    if (!cookies || !cookies.length) return;
    r.headersOut['Set-Cookie'] = cookies.map(v => prefix + v.replace(/;\s*(?:secure|path=[^;]*|domain=[^;]*)(?=;|$)/ig, '') + '; Secure; Path=/');
}
export default {incoming, outgoing};

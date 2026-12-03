<?php

/** Show connection instructions until both mail endpoints are configured. */
class umbrel_setup extends rcube_plugin
{
    public $task = 'login';

    public function init()
    {
        $this->add_hook('template_object_loginform', [$this, 'instructions']);
        $this->add_hook('authenticate', static function ($args) {
            $args['abort'] = true;
            return $args;
        });
    }

    public function instructions($args)
    {
        $args['content'] = <<<'HTML'
<h2>Connect your mailbox</h2>
<p>Open Roundcube’s advanced app settings on your Umbrel and enter the servers supplied by your mail provider.</p>
<dl>
  <dt>IMAP_SERVER</dt><dd>Incoming mail, e.g. <code>ssl://imap.example.org:993</code></dd>
  <dt>SMTP_SERVER</dt><dd>Outgoing mail, e.g. <code>tls://smtp.example.org:587</code></dd>
</dl>
<p>Save both settings and reopen Roundcube to sign in with your mailbox credentials.</p>
HTML;
        return $args;
    }
}

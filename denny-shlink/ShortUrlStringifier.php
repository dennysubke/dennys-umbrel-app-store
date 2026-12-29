<?php

declare(strict_types=1);

namespace Shlinkio\Shlink\Core\ShortUrl\Helper;

use Laminas\Diactoros\Uri;
use Override;
use Shlinkio\Shlink\Core\Config\Options\UrlShortenerOptions;
use Shlinkio\Shlink\Core\ShortUrl\Entity\ShortUrl;
use Shlinkio\Shlink\Core\ShortUrl\Model\ShortUrlIdentifier;

use function sprintf;

// Shlink v5.2.1 (MIT, see NOTICE). Preserve the port of the Umbrel HTTPS origin.
readonly class ShortUrlStringifier implements ShortUrlStringifierInterface
{
    public function __construct(
        private UrlShortenerOptions $urlShortenerOptions = new UrlShortenerOptions(),
        private string $basePath = '',
    ) {}

    #[Override]
    /** @inheritDoc */
    public function stringify(ShortUrl|ShortUrlIdentifier $shortUrl): string
    {
        $shortUrlIdentifier = $shortUrl instanceof ShortUrl ? ShortUrlIdentifier::fromShortUrl($shortUrl) : $shortUrl;

        // The raw domain may contain both the domain and a common base path. We need to split it.
        $rawDomain = $this->domain($shortUrlIdentifier);
        [$host, $path, $port] = (static function () use ($rawDomain) {
            if ($rawDomain === '') {
                return ['', '', null];
            }

            $tempUri = new Uri('https://' . $rawDomain);
            return [$tempUri->getHost(), $tempUri->getPath(), $tempUri->getPort()];
        })();

        $uriWithoutShortCode = new Uri()
            ->withScheme($this->urlShortenerOptions->schema)
            ->withHost($host)
            ->withPort($port)
            ->withPath($path . $this->basePath)
            ->__toString();

        // The short code needs to be appended to avoid it from being URL-encoded
        return sprintf('%s/%s', $uriWithoutShortCode, $shortUrlIdentifier->shortCode);
    }

    #[Override]
    /** @inheritDoc */
    public function domain(ShortUrl|ShortUrlIdentifier $shortUrlIdentifier): string
    {
        $authority = $shortUrlIdentifier instanceof ShortUrl
            ? $shortUrlIdentifier->domain?->authority
            : $shortUrlIdentifier->domain;
        return $authority ?? $this->urlShortenerOptions->defaultDomain;
    }
}

/**
 * Next.js Document - HTML Wrapper
 * Sets up base HTML structure and metadata
 */

import { Html, Head, Main, NextScript } from 'next/document';

export default function Document() {
  return (
    <Html lang="en">
      <Head>
        <meta charSet="utf-8" />
        <meta name="theme-color" content="#000000" />
      </Head>
      <body className="bg-slate-900 text-slate-50">
        <Main />
        <NextScript />
      </body>
    </Html>
  );
}

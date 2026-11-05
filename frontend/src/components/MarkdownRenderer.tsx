import ReactMarkdown, { type Options } from "react-markdown";

const ALLOWED_ELEMENTS = ["p", "br", "strong", "em", "ul", "ol", "li", "a", "code"];

export function MarkdownRenderer({
  source,
  className = "",
  allowedElements = ALLOWED_ELEMENTS,
  remarkPlugins,
  rehypePlugins,
}: {
  source: string;
  className?: string;
  allowedElements?: string[];
  remarkPlugins?: Options["remarkPlugins"];
  rehypePlugins?: Options["rehypePlugins"];
}) {
  return (
    <div className={`markdown-body ${className}`.trim()}>
      <ReactMarkdown
        allowedElements={allowedElements}
        unwrapDisallowed
        skipHtml
        remarkPlugins={remarkPlugins}
        rehypePlugins={rehypePlugins}
        components={{
          a: ({ href, children, title }) => (
            <a href={href} title={title} target="_blank" rel="noopener noreferrer">
              {children}
            </a>
          ),
        }}
      >
        {source}
      </ReactMarkdown>
    </div>
  );
}

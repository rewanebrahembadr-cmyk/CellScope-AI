export default function Link({ href, children, ...props }) {
  const route = href.startsWith("/#") ? href.slice(1) : href.startsWith("/") ? "#" + href : href;
  return <a href={route} {...props}>{children}</a>;
}

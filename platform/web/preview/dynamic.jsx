import { Suspense, lazy } from "react";

export default function dynamic(loader, options) {
  const Deferred = lazy(async () => ({ default: await loader() }));
  const Loading = options?.loading;
  return props => <Suspense fallback={Loading ? <Loading /> : null}><Deferred {...props} /></Suspense>;
}

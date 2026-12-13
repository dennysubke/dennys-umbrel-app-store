// Both pages are ordinary same-origin documents backed by the same browser storage.
const router = {
  push: (url: string) => location.assign(url),
  replace: (url: string) => location.replace(url),
  back: () => history.back(),
}
export const useRouter = () => router
export const useParams = () => ({ project_id: location.pathname.split("/")[2] })

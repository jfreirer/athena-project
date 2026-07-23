import { ReactQueryDevtools } from '@tanstack/react-query-devtools'
import { Button } from '@/components/ui/button'

function App() {
  return (
    <>
      <div className="flex min-h-screen items-center justify-center">
        <Button>Get started</Button>
      </div>
      <ReactQueryDevtools initialIsOpen={false} />
    </>
  )
}

export default App

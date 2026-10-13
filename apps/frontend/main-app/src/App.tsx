import { ReactQueryDevtools } from '@tanstack/react-query-devtools'
import { Button } from '@/components/ui/button'
import {
  Table,
  TableHeader,
  TableBody,
  TableHead,
  TableRow,
  TableCell,
} from '@/components/ui/table'

function App() {
  return (
    <>
      <div className="flex min-h-screen items-center justify-center">
        <Button>Get started</Button>
      </div>
      <div className="flex min-h-screen items-center justify-center">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Header 1</TableHead>
              <TableHead>Header 2</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            <TableRow>
              <TableCell>Cell 1</TableCell>
              <TableCell>Cell 2</TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>
      <ReactQueryDevtools initialIsOpen={false} />
    </>
  )
}

export default App

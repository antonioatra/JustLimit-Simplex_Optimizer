import { Navigate, RouterProvider, createBrowserRouter } from 'react-router-dom'

import { AppLayout } from '../layouts/AppLayout'
import { CustomerDetailPage } from '../pages/CustomerDetailPage'
import { ImpactAnalysisPage } from '../pages/ImpactAnalysisPage'
import { NotFoundPage } from '../pages/NotFoundPage'
import { ResultsHistoryPage } from '../pages/ResultsHistoryPage'
import { SimulatorPage } from '../pages/SimulatorPage'

const router = createBrowserRouter([
  {
    path: '/',
    element: <AppLayout />,
    children: [
      {
        index: true,
        element: <Navigate to="/simulador" replace />,
      },
      {
        path: 'simulador',
        element: <SimulatorPage />,
      },
      {
        path: 'comparacao',
        element: <ImpactAnalysisPage />,
      },
      {
        path: 'historico',
        element: <ResultsHistoryPage />,
      },
      {
        path: 'historico/:customerToken',
        element: <CustomerDetailPage />,
      },
      {
        path: '*',
        element: <NotFoundPage />,
      },
    ],
  },
])

export function AppRouter() {
  return <RouterProvider router={router} />
}

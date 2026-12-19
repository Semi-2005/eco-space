import { createBrowserRouter } from 'react-router'
import AppLayout from './components/AppLayout'
import AdminLayout from './pages/Admin/AdminLayout'
import AdminEnergy from './pages/Admin/Energy'
import AdminExams from './pages/Admin/Exams'
import AdminPrecool from './pages/Admin/Precool'
import AdminReport from './pages/Admin/Report'
import AdminRooms from './pages/Admin/Rooms'
import AdminRules from './pages/Admin/Rules'
import AdminSchedule from './pages/Admin/Schedule'
import Camera from './pages/Camera'
import Dashboard from './pages/Dashboard'
import Devices from './pages/Devices'
import EmptyRooms from './pages/EmptyRooms'
import Energy from './pages/Energy'
import NotFound from './pages/NotFound'
import RoomDetail from './pages/RoomDetail'

export const router = createBrowserRouter([
  {
    path: '/',
    Component: AppLayout,
    children: [
      { index: true, Component: Dashboard },
      { path: 'siniflar/:roomId', Component: RoomDetail },
      { path: 'bos-siniflar', Component: EmptyRooms },
      { path: 'enerji', Component: Energy },
      { path: 'cihazlar', Component: Devices },
      {
        path: 'yonetim',
        Component: AdminLayout,
        children: [
          { index: true, Component: AdminRules },
          { path: 'siniflar', Component: AdminRooms },
          { path: 'program', Component: AdminSchedule },
          { path: 'sinavlar', Component: AdminExams },
          { path: 'on-sogutma', Component: AdminPrecool },
          { path: 'enerji', Component: AdminEnergy },
          { path: 'rapor', Component: AdminReport },
        ],
      },
      { path: '*', Component: NotFound },
    ],
  },
  // Telefonda tam ekran açılır, panel menüsünü göstermez.
  { path: '/kamera', Component: Camera },
])

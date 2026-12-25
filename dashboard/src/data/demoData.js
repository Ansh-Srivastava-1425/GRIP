import {
  AlertTriangle,
  Bot,
  CheckCircle2,
  Cpu,
  Radio,
  Workflow,
} from 'lucide-react'

export const metrics = [
  {
    label: 'Registered Robots',
    value: '03',
    detail: 'Sample fleet configuration',
    icon: Bot,
    color: 'cyan',
  },
  {
    label: 'Active Tasks',
    value: '02',
    detail: '1 executing · 1 queued',
    icon: Workflow,
    color: 'blue',
  },
  {
    label: 'Completed Tasks',
    value: '24',
    detail: 'Sample session statistics',
    icon: CheckCircle2,
    color: 'green',
  },
  {
    label: 'Safety Events',
    value: '01',
    detail: '1 requires review',
    icon: AlertTriangle,
    color: 'amber',
  },
]

export const robots = [
  {
    name: 'GRIP-01',
    type: 'Mobile manipulator',
    location: 'Assembly Zone A',
    status: 'Online',
    battery: '92%',
    task: 'Object relocation',
    icon: Bot,
  },
  {
    name: 'GRIP-02',
    type: 'Collaborative arm',
    location: 'Workstation B',
    status: 'Executing',
    battery: '76%',
    task: 'Component inspection',
    icon: Cpu,
  },
  {
    name: 'GRIP-03',
    type: 'Mobile robot',
    location: 'Charging Station',
    status: 'Idle',
    battery: '48%',
    task: 'No active task',
    icon: Radio,
  },
]

export const activities = [
  {
    time: '10:42:18',
    title: 'Task execution started',
    description: 'Component inspection · GRIP-02',
    status: 'info',
  },
  {
    time: '10:41:05',
    title: 'Task completed',
    description: 'Object relocation · GRIP-01',
    status: 'success',
  },
  {
    time: '10:38:42',
    title: 'Safety review required',
    description: 'Interrupted action awaiting reconciliation',
    status: 'warning',
  },
  {
    time: '10:35:12',
    title: 'Robot connected',
    description: 'GRIP-03 · Charging Station',
    status: 'success',
  },
]

import { TrailCollection } from './Trails';

export default {
  title: 'Explore/Trail collection',
  component: TrailCollection,
  parameters: { controls: { expanded: true } },
  args: { title: 'Weekend trails', showTime: true },
  argTypes: {
    title: { control: 'text', type: 'string', description: 'Heading above the trail cards' },
    showTime: { control: 'boolean', type: 'boolean', description: 'Show the estimated hiking time' },
  },
};

export const AllTrails = {};
export const ShortLabels = { args: { title: 'Day hikes', showTime: false } };

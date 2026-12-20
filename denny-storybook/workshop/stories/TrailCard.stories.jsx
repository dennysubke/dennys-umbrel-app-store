import React from 'react';
import { TrailCard, routes } from './Trails';

export default {
  title: 'Components/Trail card',
  component: TrailCard,
  tags: ['autodocs'],
  render: args => <TrailCard key={args.trail + args.saved} {...args} />,
  parameters: {
    docs: { description: { component: 'Show the destination, distance and difficulty of one hike. Select the heart to save it for later.' } },
  },
  argTypes: {
    trail: { options: Object.keys(routes), control: 'select', description: 'Route and its landscape' },
    saved: { description: 'Start with the trail saved' },
    showTime: { description: 'Include the hiking time' },
  },
  args: { trail: 'Sunrise Ridge', saved: false, showTime: true },
};

export const Default = {};
export const Saved = { args: { trail: 'Glacier Lake', saved: true } };
export const Compact = { args: { trail: 'Violet Summit', showTime: false } };

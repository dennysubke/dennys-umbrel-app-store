import { Difficulty } from './Trails';

export default {
  title: 'Components/Difficulty',
  component: Difficulty,
  tags: ['autodocs'],
  parameters: { docs: { description: { component: 'Label each trail with its difficulty in words as well as color.' } } },
  argTypes: { level: { options: ['Easy', 'Moderate', 'Hard'], control: 'inline-radio' } },
};

export const Easy = { args: { level: 'Easy' } };
export const Moderate = { args: { level: 'Moderate' } };
export const Hard = { args: { level: 'Hard' } };

import React, { useState } from 'react';
import { expect } from 'storybook/test';

function PackingList({ title, packed }) {
  const items = ['Water bottle', 'Trail map', 'Rain jacket', 'First aid kit'];
  const [checked, setChecked] = useState(items.slice(0, packed));
  function toggle(item) {
    setChecked(current => current.includes(item) ? current.filter(i => i !== item) : [...current, item]);
  }
  return (
    <section className="gear">
      <header><h2>{title}</h2><strong aria-live="polite">{checked.length} of {items.length} packed</strong></header>
      <progress aria-label="Packed items" max={items.length} value={checked.length} />
      {items.map(item => (
        <label key={item}>
          <input type="checkbox" checked={checked.includes(item)} onChange={() => toggle(item)} />
          {item}
        </label>
      ))}
    </section>
  );
}

export default {
  title: 'Components/Packing list',
  component: PackingList,
  render: args => <PackingList key={args.packed} {...args} />,
  args: { title: 'Day hike', packed: 2 },
  argTypes: { packed: { control: { type: 'range', min: 0, max: 4, step: 1 } } },
};

export const InProgress = {};
export const Ready = { args: { packed: 4 } };
export const PackLastItem = {
  args: { packed: 3 },
  play: async ({ canvas, userEvent }) => {
    const kit = canvas.getByRole('checkbox', { name: 'First aid kit' });
    await expect(kit).not.toBeChecked();
    await userEvent.click(kit);
    await expect(kit).toBeChecked();
    await expect(canvas.getByText('4 of 4 packed')).toBeVisible();
  },
};

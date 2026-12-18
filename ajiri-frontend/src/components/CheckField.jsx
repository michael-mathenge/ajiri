import { Checkbox } from '@heroui/react'

// HeroUI's checkbox keeps a real, labelled input underneath, so forms, labels
// and tests behave as they did with the native checkbox.
// see docs/CONCEPTS.md#heroui-visual-theme
export default function CheckField({
  checked,
  disabled,
  onChange,
  children,
  ...props
}) {
  return (
    <Checkbox
      className="check-field"
      isSelected={checked}
      isDisabled={disabled}
      onChange={onChange}
      {...props}
    >
      <Checkbox.Content>
        <Checkbox.Control>
          <Checkbox.Indicator />
        </Checkbox.Control>
        <span>{children}</span>
      </Checkbox.Content>
    </Checkbox>
  )
}

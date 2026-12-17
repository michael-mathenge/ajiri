import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { afterEach } from 'vitest'

// Remove prior screens between tests so their labels cannot affect later flows.
// see docs/CONCEPTS.md#component-flow-tests

afterEach(() => cleanup())

// jsdom has no layout engine; HeroUI's toast stack measures heights with this.
globalThis.ResizeObserver ??= class {
  observe() {}
  unobserve() {}
  disconnect() {}
}

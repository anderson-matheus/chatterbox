import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import MessageBubble from './MessageBubble'

describe('MessageBubble', () => {
  it('renders user messages right-aligned with the user style', () => {
    const { container } = render(<MessageBubble role="user" content="oi" />)
    expect(screen.getByText('oi')).toBeInTheDocument()
    expect(container.querySelector('.bubble-row')).toHaveClass('right')
    expect(container.querySelector('.bubble')).toHaveClass('bubble-user')
  })

  it('renders ai messages left-aligned with the neutral style', () => {
    const { container } = render(
      <MessageBubble role="ai" content="a terra é plana" />,
    )
    expect(screen.getByText('a terra é plana')).toBeInTheDocument()
    expect(container.querySelector('.bubble-row')).toHaveClass('left')
    expect(container.querySelector('.bubble')).toHaveClass('bubble-ai')
  })
})

import { Component, type ReactNode } from 'react'

/** Keep navigation and account controls available when a page cannot open. */
export class PageBoundary extends Component<{children: ReactNode}, {failed: boolean}> {
  state = { failed: false }
  static getDerivedStateFromError() { return { failed: true } }
  render() {
    if (this.state.failed) return <section className="card" role="alert">
      <h2>This page could not be opened</h2>
      <p>Reload the website to try again. You can also use the navigation above to open another page.</p>
      <button className="btn-primary" onClick={() => window.location.reload()}>Reload website</button>
    </section>
    return this.props.children
  }
}

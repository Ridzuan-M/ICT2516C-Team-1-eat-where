// Catches render errors anywhere below it and shows a generic fallback instead
// of a blank/crashed page. Never renders the raw error to the user (SR-09).
import { Component } from "react";

export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div style={{ fontFamily: "system-ui, sans-serif", padding: "2rem" }}>
          <h1>Something went wrong</h1>
          <p>Please refresh the page. If the problem persists, contact the team.</p>
        </div>
      );
    }
    return this.props.children;
  }
}

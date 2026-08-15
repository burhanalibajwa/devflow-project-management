import { Component } from "react";

export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  componentDidCatch(error, info) {
    // Logged client-side only — never shown to the user, per the
    // "no raw stack traces" requirement.
    console.error("Unhandled error in DevFlow UI:", error, info);
  }

  handleReload = () => {
    window.location.href = "/dashboard";
  };

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex min-h-screen flex-col items-center justify-center gap-4 px-6 text-center">
          <h1 className="text-xl font-semibold text-slate-800 dark:text-slate-100">
            Something went wrong.
          </h1>
          <p className="max-w-sm text-sm text-slate-500 dark:text-slate-400">
            Please try again. If the problem keeps happening, let us know
            using the feedback option in your account settings.
          </p>
          <button
            onClick={this.handleReload}
            className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700"
          >
            Back to dashboard
          </button>
        </div>
      );
    }

    return this.props.children;
  }
}

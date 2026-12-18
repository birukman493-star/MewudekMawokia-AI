export function Home() {
  return (
    <section className="page">
      <h1>Know when someone <span style={{ color: 'var(--primary-h)' }}>needs help.</span></h1>
      <p>SafeMotion AI uses an ordinary webcam to detect falls and alert caregivers.</p>
    </section>
  );
}

export function About() {
  return (
    <section className="page">
      <h1>About SafeMotion AI</h1>
      <p>A privacy-preserving, low-cost camera system for mobility monitoring and fall detection.</p>
    </section>
  );
}

export function Contact() {
  return (
    <section className="page">
      <h1>Contact</h1>
      <p>Email: hello@safemotion.ai</p>
    </section>
  );
}
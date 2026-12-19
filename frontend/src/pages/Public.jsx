import { useState } from 'react';
import { Link } from 'react-router-dom';
import PoseTelemetryStage from '../components/PoseTelemetryStage';

const FEATURES = [
    { icon: 'F', title: 'Fall detection', text: 'Flags sudden drops and confirms a lying position before alerting.' },
    { icon: 'B', title: 'Personal baseline', text: "Compares each person's movement against their own normal pattern." },
    { icon: 'A', title: 'Caregiver alerts', text: 'Real-time push alerts, with SMS fallback and local-language voice.' },
    { icon: 'P', title: 'Privacy first', text: 'Local processing; movement measurements stored instead of raw video.' },
];

const STEPS = [
    { n: '01', title: 'Observe', text: 'Webcam captures pose landmarks.' },
    { n: '02', title: 'Analyse', text: 'Joint angles and trunk posture are measured.' },
    { n: '03', title: 'Confirm', text: 'A fall triggers only after sustained lying.' },
    { n: '04', title: 'Alert', text: 'Caregivers are notified immediately.' },
];

const PRINCIPLES = [
    ['Affordable hardware', 'Laptop webcam'],
    ['Privacy', 'Local-first'],
    ['Personalisation', 'Individual baselines'],
    ['Accessibility', 'Local languages'],
];

const TECH = [
    'Python', 'OpenCV', 'MediaPipe Pose', 'NumPy',
    'FastAPI', 'React', 'SQLite', 'WebSockets',
];

const VALUES = [
    { title: 'Mission', text: 'Make intelligent movement monitoring affordable and privacy-preserving.' },
    { title: 'Vision', text: 'Families who know when a loved one needs help, even from another room.' },
    { title: 'Values', text: "Dignity, safety, and respect for every person's privacy." },
];

function Footer() {
    return (
        <footer className="pub-foot">
            <span>© SafeMotion AI</span>
            <span>Privacy · Terms · Contact</span>
        </footer>
    );
}

export function Home() {
    return (
        <section className="pub home-hero">
            <div className="pub-hero">
                <div>
                    <span className="pub-pill">
                        <span className="pub-dot" /> Local processing · No wearables needed
                    </span>
                    <h1 className="hero-title">
                        Know when someone <span className="pub-grad">needs help</span>, even when no one is in the room.
                    </h1>
                    <p className="hero-subtitle">
                        SafeMotion AI uses an ordinary webcam and pose estimation to detect falls, learn each
                        person's normal movement, and alert caregivers in seconds, with video processed on-device.
                    </p>
                    <div className="pub-cta">
                        <Link to="/register" className="btn btn-primary">Start monitoring</Link>
                        <Link to="/login" className="btn">Log in</Link>
                    </div>
                </div>

                <PoseTelemetryStage />
            </div>

            <div className="pub-section">
                <p className="eyebrow pub-center">Features</p>
                <h2 className="pub-h2 pub-center">Built for homes and care centers</h2>
                <div className="pub-grid pub-g4">
                    {FEATURES.map((f) => (
                        <div className="glass pub-card" key={f.title}>
                            <div className="pub-icon">{f.icon}</div>
                            <h3>{f.title}</h3>
                            <p className="pub-muted">{f.text}</p>
                        </div>
                    ))}
                </div>
            </div>

            <div className="pub-section">
                <p className="eyebrow pub-center">How it works</p>
                <h2 className="pub-h2 pub-center">Four steps from camera to caregiver</h2>
                <div className="pub-grid pub-g4">
                    {STEPS.map((s) => (
                        <div className="glass pub-card" key={s.n}>
                            <b className="pub-step-n">{s.n}</b>
                            <h3>{s.title}</h3>
                            <p className="pub-muted">{s.text}</p>
                        </div>
                    ))}
                </div>
            </div>

            <Footer />
        </section>
    );
}

export function About() {
    return (
        <section className="pub">
            <div className="pub-hero">
                <div>
                    <p className="eyebrow">About the project</p>
                    <h1 className="pub-h1">
                        Technology with a <span className="pub-grad">human purpose.</span>
                    </h1>
                    <p className="pub-lead">
                        A fall can happen in seconds, but being unnoticed can cost precious time. SafeMotion AI was
                        born from a real loss in a neighbourhood and a question: what if a system could alert family
                        the moment someone falls?
                    </p>
                </div>

                <div className="glass">
                    <h3 style={{ marginBottom: 14 }}>Our principles</h3>
                    {PRINCIPLES.map(([label, value]) => (
                        <div className="pub-row" key={label}>
                            <span>{label}</span>
                            <span className="pub-muted">{value}</span>
                        </div>
                    ))}
                </div>
            </div>

            <div className="pub-section">
                <p className="eyebrow">Technology</p>
                <h2 className="pub-h2" style={{ margin: '10px 0 24px' }}>Built with open tools</h2>
                <div className="pub-tech">
                    {TECH.map((t) => (
                        <span className="pub-pill" key={t}>{t}</span>
                    ))}
                </div>
            </div>

            <div className="pub-section pub-grid pub-g3">
                {VALUES.map((v) => (
                    <div className="glass pub-card" key={v.title}>
                        <h3 className="pub-grad pub-value-title">{v.title}</h3>
                        <p className="pub-muted">{v.text}</p>
                    </div>
                ))}
            </div>

            <Footer />
        </section>
    );
}

export function Contact() {
    const [sent, setSent] = useState(false);

    const handleSubmit = (e) => {
        e.preventDefault();
        setSent(true);
    };

    return (
        <section className="pub">
            <div className="pub-grid pub-g2" style={{ alignItems: 'start' }}>
                <div>
                    <p className="eyebrow">Contact</p>
                    <h1 className="pub-h1 pub-contact-title">
                        Let's talk about <span className="pub-grad">safer homes.</span>
                    </h1>
                    <p className="pub-muted pub-contact-lead">
                        Caregivers, care centres, researchers, or families: send a message and we'll get back to you.
                    </p>

                    <div className="glass" style={{ marginBottom: 16 }}>
                        <p className="eyebrow">Email</p>
                        <p style={{ marginTop: 6 }}>hello@safemotion.ai</p>
                    </div>
                    <div className="glass">
                        <p className="eyebrow">Support hours</p>
                        <p style={{ marginTop: 6 }}>Mon–Fri, 9:00–17:00</p>
                    </div>
                </div>

                <form className="glass" onSubmit={handleSubmit}>
                    {sent ? (
                        <div className="pub-thanks">
                            <h3>Thank you!</h3>
                            <p className="pub-muted" style={{ marginTop: 8 }}>
                                We've received your message and will get back to you.
                            </p>
                        </div>
                    ) : (
                        <>
                            <div className="field-row">
                                <div className="field">
                                    <label htmlFor="first-name">First name</label>
                                    <input id="first-name" placeholder="Amina" required />
                                </div>
                                <div className="field">
                                    <label htmlFor="last-name">Last name</label>
                                    <input id="last-name" placeholder="Bekele" required />
                                </div>
                            </div>

                            <div className="field">
                                <label htmlFor="contact-email">Email</label>
                                <input id="contact-email" type="email" placeholder="you@example.com" required />
                            </div>

                            <div className="field">
                                <label htmlFor="contact-role">I am a</label>
                                <select id="contact-role" defaultValue="Caregiver">
                                    <option>Caregiver</option>
                                    <option>Patient</option>
                                    <option>Care centre</option>
                                    <option>Other</option>
                                </select>
                            </div>

                            <div className="field">
                                <label htmlFor="contact-message">Message</label>
                                <textarea id="contact-message" rows={5} placeholder="How can we help?" required />
                            </div>

                            <button className="btn btn-primary pub-block" type="submit">
                                Send message
                            </button>
                        </>
                    )}
                </form>
            </div>

            <Footer />
        </section>
    );
}
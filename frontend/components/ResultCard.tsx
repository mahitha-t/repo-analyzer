import React from 'react';

type Props = {
  path: string;
  score: number;
  similarity: number; // percent 0-100
};

export default function ResultCard({ path, score, similarity }: Props) {
  return (
    <div className="result-card">
      <div className="result-row">
        <div className="result-path">{path}</div>
        <div className="result-meta">{similarity}%</div>
      </div>
      <div className="similarity-bar">
        <div className="similarity-fill" style={{ width: `${similarity}%` }} />
      </div>
      <div className="muted small">raw score: {score.toFixed(4)}</div>
    </div>
  );
}

import { useState } from 'react'
import { Panel } from '../components'

const infosys = 'https://takeuforward.org/blogs/interview-experience/how-i-cleared-the-infosys-specialist-programmer-l1-interview'
const exercises = [
  { source: 'LeetCode', title: 'LRU Cache', prompt: 'After a cache hit, how can you update recency and still evict the oldest entry in constant time?', url: 'https://leetcode.com/problems/lru-cache/', company: 'Amazon', report: 'https://www.geeksforgeeks.org/interview-experiences/amazon-interview-experience-sde-1-2/' },
  { source: 'LeetCode', title: 'Two Sum', prompt: 'Can you find the two indices in one pass, including when the same value appears twice?', url: 'https://leetcode.com/problems/two-sum/' },
  { source: 'LeetCode', title: 'Valid Parentheses', prompt: 'Trace your stack on ([)] and explain the first mismatch.', url: 'https://leetcode.com/problems/valid-parentheses/' },
  { source: 'LeetCode', title: 'Top K Frequent Elements', prompt: 'Once you have counted each value, how would you avoid sorting every distinct key?', url: 'https://leetcode.com/problems/top-k-frequent-elements/', company: 'Infosys', report: infosys },
  { source: 'TUF', title: 'Next Permutation', prompt: 'Trace the change from [2, 4, 3, 1] to its next ordering. What happens at the last ordering?', url: 'https://takeuforward.org/practice/dsa/next-permutation' },
  { source: 'TUF', title: 'Sort an array of 0s, 1s and 2s', prompt: 'Describe the regions of your array after each swap. Which region still needs inspection?', url: 'https://takeuforward.org/practice/dsa/sort-an-array-of-0%27s-1%27s-and-2%27s', company: 'Infosys', report: infosys },
  { source: 'GFG', title: 'Maximum subarray sum', prompt: 'What should your algorithm return when every entry is negative?', url: 'https://www.geeksforgeeks.org/problems/kadanes-algorithm-1587115620/1' },
  { source: 'GFG', title: 'Equilibrium point', prompt: 'Explain how you would compare the left and right sums without summing both sides again.', url: 'https://www.geeksforgeeks.org/problems/equilibrium-point-1587115620/1' },
  { source: 'GFG', title: 'Detect a linked-list loop', prompt: 'Why must two pointers travelling at different speeds eventually meet inside a cycle?', url: 'https://www.geeksforgeeks.org/problems/detect-loop-in-linked-list/1' },
]

const faqs = [
  ['How would you introduce yourself for this role?', 'Choose one relevant project. Explain what you built, what you contributed and how it connects to the role.'],
  ['Why did you choose this company?', 'Name a product or team you researched. Connect one concrete part of its work to something you have tried yourself.'],
  ['What skill are you still developing?', 'Give a recent example, describe the change you made and say how you will measure improvement.'],
  ['Which achievement best shows what you can do?', 'Describe the starting point, your individual contribution and an outcome you can demonstrate.'],
  ['How did you work through a difficult situation?', 'Explain the constraint, two options you considered, the action you took and what happened next.'],
]

export default function QuestionLibrary({ kind }: { kind: 'Coding practice' | 'Interview FAQs' }) {
  const [source, setSource] = useState('All sources')
  if (kind === 'Interview FAQs') return (
    <Panel title="Rehearse your answers">
      <p>Use an example from your own coursework, projects or work experience. Open a question for a starting point.</p>
      {faqs.map(([prompt, hint]) => <details className="faq-item" key={prompt}><summary>{prompt}</summary><p>{hint}</p></details>)}
      <a href="https://www.coursera.org/articles/common-interview-questions" target="_blank" rel="noreferrer">Read Coursera’s interview guide ↗</a>
    </Panel>
  )
  const visible = exercises.filter(item => source === 'All sources' || item.source === source || item.company === source)
  return <Panel title="Coding exercises">
    <label className="library-filter"><span>Platform or company</span>
      <select value={source} onChange={event => setSource(event.target.value)}>
        {['All sources', 'LeetCode', 'TUF', 'GFG', 'Amazon', 'Infosys'].map(name => <option key={name}>{name}</option>)}
      </select>
    </label>
    <div className="exercise-grid">{visible.map(item => <article className="exercise-card" key={item.url}>
      <small>{item.source}</small>
      <h3><a href={item.url} target="_blank" rel="noreferrer">{item.title} ↗</a></h3>
      <p>{item.prompt}</p>
      {item.report && <a className="report-link" href={item.report} target="_blank" rel="noreferrer">{item.company} · candidate report ↗</a>}
    </article>)}</div>
  </Panel>
}

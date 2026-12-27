import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { useDashboard } from '../context/DashboardContext';
import { LayoutDashboard, Wallet, Server, RefreshCw, TrendingUp, Cpu, ArrowUpRight, ArrowDownRight, Filter, MessageSquare, Plus, Send, Zap, Loader2, User, ChevronUp, Pencil, Check } from 'lucide-react';
import { AreaChart, Area, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import axios from 'axios';
import './Dashboard.css';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const SidebarItem = ({ icon: Icon, label, active, onClick }: any) => (
  <button className={`sidebar-item ${active ? 'active' : ''}`} onClick={onClick}>
    <Icon size={18} />
    <span>{label}</span>
  </button>
);

/* ===== Stat Card (Small) ===== */
const StatCard = ({ label, value, sub, color, icon: Icon }: any) => (
  <div className="glass-card stat-card">
    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
      <div>
        <div style={{ fontSize: '12px', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.5px', marginBottom: '8px' }}>
          {label}
        </div>
        <div className="stat-big" style={{ color: color || 'var(--text-primary)' }}>{value}</div>
        {sub && <p style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '2px' }}>{sub}</p>}
      </div>
      {Icon && <Icon size={20} style={{ color: color || 'var(--accent)', opacity: 0.6 }} />}
    </div>
  </div>
);

/* ===== Wallet Card ===== */
const WalletCard = ({ balance, onRefresh }: { balance: number, onRefresh: () => void }) => (
  <div className="glass-card wallet-card">
    <div className="wallet-header">
      <span>Total Balance</span>
      <button onClick={onRefresh} className="btn-icon" title="Refresh"><RefreshCw size={14} /></button>
    </div>
    <div className="wallet-balance">${balance.toFixed(2)}</div>
    <div className="wallet-actions">
      <button className="btn-primary-sm">Add Funds</button>
    </div>
  </div>
);

/* ===== Recent Chats (Overview) ===== */
const RecentChats = ({ onSelectChat }: { onSelectChat: (id: string) => void }) => {
  const { sessions } = useDashboard();

  // Show only sessions that have jobs
  const activeSessions = sessions.filter(s => s.jobs.length > 0).sort((a, b) => {
    const tA = a.jobs.length ? new Date(a.jobs[a.jobs.length-1].created_at).getTime() : 0;
    const tB = b.jobs.length ? new Date(b.jobs[b.jobs.length-1].created_at).getTime() : 0;
    return tB - tA;
  });

  return (
    <div className="glass-card">
      <div className="card-header">
        <h3>Recent Chats</h3>
      </div>
      {activeSessions.length === 0 ? (
          <div className="empty-state">
            <MessageSquare size={40} className="opacity-50" style={{ color: 'var(--accent)' }} />
            <p>No active chat sessions yet.</p>
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', maxHeight: '500px', overflowY: 'auto', paddingRight: '8px' }}>
            {activeSessions.map(session => {
              const successful = session.jobs.filter(j => j.status === 'COMPLETED').length;
              const uniqueModels = Array.from(new Set(session.jobs.map(j => j.model))).filter(Boolean) as string[];
              const totalCost = session.jobs.reduce((sum, j) => sum + (parseFloat(j.cost || '0') || 0), 0);

              return (
              <div 
                key={session.id} 
                className="sidebar-item"
                style={{
                  padding: '16px', borderRadius: '12px', cursor: 'pointer',
                  background: 'var(--bg-secondary)', border: '1px solid var(--border)',
                  borderLeft: '4px solid var(--accent)',
                  boxShadow: '0 4px 12px rgba(0,0,0,0.1)',
                  display: 'flex', flexDirection: 'column', gap: '12px', alignItems: 'stretch',
                  transition: 'transform 0.2s, box-shadow 0.2s, background 0.2s',
                }}
                onClick={() => onSelectChat(session.id)}
                onMouseEnter={(e) => {
                  e.currentTarget.style.transform = 'translateY(-2px)';
                  e.currentTarget.style.boxShadow = '0 6px 16px rgba(0,0,0,0.2)';
                  e.currentTarget.style.background = 'rgba(255,255,255,0.03)';
                }}
                onMouseLeave={(e) => {
                  e.currentTarget.style.transform = 'none';
                  e.currentTarget.style.boxShadow = '0 4px 12px rgba(0,0,0,0.1)';
                  e.currentTarget.style.background = 'var(--bg-secondary)';
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                  <div>
                    <span style={{ fontSize: '15px', fontWeight: 600, color: 'var(--text-primary)' }}>
                      {session.name}
                    </span>
                    <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '6px', display: 'flex', gap: '12px', alignItems: 'center' }}>
                      <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                        <MessageSquare size={12} /> {session.jobs.length} Msgs
                      </span>
                      {successful > 0 && <span style={{color: 'var(--success)'}}>({successful} successful)</span>}
                      {uniqueModels.length > 0 && (
                        <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                          <Cpu size={12} /> {uniqueModels.join(', ')}
                        </span>
                      )}
                    </div>
                  </div>
                  {totalCost > 0 && (
                    <div style={{ fontSize: '13px', fontWeight: 600, color: 'var(--accent)', background: 'rgba(212,160,55,0.1)', padding: '4px 8px', borderRadius: '6px' }}>
                      ${totalCost.toFixed(2)}
                    </div>
                  )}
                </div>
                {session.jobs.length > 0 && (
                  <p style={{ fontSize: '13px', color: 'var(--text-muted)', margin: 0, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', background: 'rgba(0,0,0,0.2)', padding: '8px 12px', borderRadius: '6px' }}>
                    {session.jobs[session.jobs.length - 1]?.prompt}
                  </p>
                )}
              </div>
            )})}
          </div>
        )}
    </div>
  );
};

/* ===== Nodes Panel ===== */
const NodesPanel = () => {
  const { stats } = useDashboard();
  
  // Stats are streaming now!

  return (
    <div className="glass-card">
      <div className="card-header">
        <h3>Network</h3>
        <span style={{
          display: 'flex', alignItems: 'center', gap: '6px',
          fontSize: '12px', color: (stats?.active_nodes || 0) > 0 ? 'var(--success)' : 'var(--text-muted)'
        }}>
          <span style={{
            width: 6, height: 6, borderRadius: '50%',
            background: (stats?.active_nodes || 0) > 0 ? 'var(--success)' : 'var(--text-muted)',
            display: 'inline-block'
          }} />
          {stats?.active_nodes || 0} node{stats?.active_nodes !== 1 ? 's' : ''} online
        </span>
      </div>
      {stats ? (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px', marginTop: '8px' }}>
          <div>
            <div style={{ fontSize: '24px', fontWeight: 700, color: 'var(--accent)' }}>{stats.active_nodes}</div>
            <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Active Nodes</div>
          </div>
          <div>
            <div style={{ fontSize: '24px', fontWeight: 700, color: 'var(--text-primary)' }}>{stats.available_models}</div>
            <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Models</div>
          </div>
          <div>
            <div style={{ fontSize: '24px', fontWeight: 700, color: 'var(--success)' }}>{stats.completed_jobs}</div>
            <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Completed</div>
          </div>
        </div>
      ) : (
        <div className="empty-state">
          <Server size={40} className="opacity-50" style={{ color: 'var(--accent)' }} />
          <p>Loading network stats...</p>
        </div>
      )}
    </div>
  );
};

/* ===== Live Models ===== */
const LiveModels = () => {
  const { models } = useDashboard();

  return (
    <div className="glass-card" style={{ gridColumn: '1 / -1' }}>
      <div className="card-header">
        <h3>Live Models</h3>
        <span style={{ fontSize: '12px', color: 'var(--success)', display: 'flex', alignItems: 'center', gap: '6px' }}>
          <span style={{ width: 6, height: 6, borderRadius: '50%', background: 'var(--success)' }} />
          Real-time
        </span>
      </div>
      {models.length > 0 ? (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))', gap: '12px' }}>
          {models.map((m) => (
            <div key={m.name} style={{
              padding: '12px', borderRadius: '8px',
              background: 'rgba(255,255,255,0.03)', border: '1px solid var(--border)'
            }}>
              <div style={{ fontWeight: 600, fontSize: '14px', marginBottom: '4px', color: 'var(--text-primary)' }}>{m.name}</div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontSize: '12px', color: 'var(--accent)' }}>{m.num_providers} Provider{m.num_providers > 1 ? 's' : ''}</span>
                <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>$1.00/job</span>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="empty-state">
          <p>No models currently online.</p>
        </div>
      )}
    </div>
  );
};


/* ===== AGENT TOKEN MANAGER ===== */
const AgentTokenManager = ({ token }: { token: string | null }) => {
  const [tokens, setTokens] = useState<any[]>([]);
  const [newToken, setNewToken] = useState<string | null>(null);
  const [label, setLabel] = useState('');
  const [generating, setGenerating] = useState(false);
  const [copied, setCopied] = useState(false);

  const fetchTokens = async () => {
    try {
      const resp = await axios.get(`${API_URL}/api/core/agent-token/list/`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setTokens(resp.data);
    } catch { /* ignore */ }
  };

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { fetchTokens(); }, []);

  const generateToken = async () => {
    if (!label.trim()) {
      alert('❌ Token label is required. Please enter a label (e.g., "Home PC")');
      return;
    }
    setGenerating(true);
    try {
      const resp = await axios.post(`${API_URL}/api/core/agent-token/generate/`, {
        label: label.trim()
      }, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setNewToken(resp.data.token);
      setLabel('');
      fetchTokens();
    } catch (err: any) {
      alert(err.response?.data?.error || 'Failed to generate token');
    }
    setGenerating(false);
  };

  const revokeToken = async (id: number) => {
    if (!confirm('Revoke this token? Any agent using it will be disconnected.')) return;
    try {
      await axios.post(`${API_URL}/api/core/agent-token/${id}/revoke/`, {}, {
        headers: { Authorization: `Bearer ${token}` }
      });
      fetchTokens();
    } catch { /* ignore */ }
  };

  const copyToken = () => {
    if (newToken) {
      navigator.clipboard.writeText(newToken);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  return (
    <div className="glass-card">
      <div className="card-header">
        <h3>🔑 Agent Tokens</h3>
        <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Secure authentication for GPU agents</span>
      </div>

      {/* Generate Token */}
      <div style={{
        display: 'flex', gap: '8px', marginBottom: '16px', alignItems: 'center'
      }}>
        <input
          type="text"
          placeholder="Token label (e.g. 'Home PC') *required"
          value={label}
          onChange={e => setLabel(e.target.value)}
          required
          style={{
            flex: 1, padding: '8px 12px', borderRadius: '6px', fontSize: '13px',
            background: 'rgba(255,255,255,0.04)', border: '1px solid var(--border)',
            color: 'var(--text-primary)', fontFamily: 'var(--font-body)'
          }}
        />
        <button
          className="btn-primary-sm"
          onClick={generateToken}
          disabled={generating || !label.trim()}
          style={{ whiteSpace: 'nowrap', opacity: !label.trim() ? 0.5 : 1, cursor: !label.trim() ? 'not-allowed' : 'pointer' }}
        >
          {generating ? 'Generating...' : '+ Generate Token'}
        </button>
      </div>

      {/* Show new token (once) */}
      {newToken && (
        <div style={{
          padding: '16px', borderRadius: '10px', marginBottom: '16px',
          background: 'rgba(34,197,94,0.08)', border: '1px solid rgba(34,197,94,0.25)'
        }}>
          <div style={{ fontSize: '12px', color: 'var(--success)', fontWeight: 700, marginBottom: '8px' }}>
            ⚠️ SAVE THIS TOKEN — It will NOT be shown again!
          </div>
          <div style={{
            display: 'flex', alignItems: 'center', gap: '8px',
            background: 'rgba(0,0,0,0.3)', padding: '10px 14px', borderRadius: '8px',
            fontFamily: 'monospace', fontSize: '13px', color: 'var(--text-primary)',
            wordBreak: 'break-all'
          }}>
            <span style={{ flex: 1 }}>{newToken}</span>
            <button
              onClick={copyToken}
              style={{
                padding: '4px 12px', borderRadius: '4px', fontSize: '11px', fontWeight: 700,
                background: copied ? 'rgba(34,197,94,0.2)' : 'rgba(255,255,255,0.1)',
                color: copied ? 'var(--success)' : 'var(--text-primary)',
                border: 'none', cursor: 'pointer', whiteSpace: 'nowrap'
              }}
            >
              {copied ? '✓ Copied!' : 'Copy'}
            </button>
          </div>
          <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '8px' }}>
            Run the agent and paste this token when prompted.
          </div>
        </div>
      )}

      {/* Active tokens list */}
      {tokens.length > 0 ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
          {tokens.map(t => (
            <div key={t.id} style={{
              display: 'flex', justifyContent: 'space-between', alignItems: 'center',
              padding: '10px 14px', borderRadius: '8px',
              background: 'rgba(255,255,255,0.02)', border: '1px solid var(--border)'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <span style={{ fontSize: '16px' }}>🔑</span>
                <div>
                  <div style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-primary)' }}>{t.label}</div>
                  <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                    {t.token_prefix} · Created {new Date(t.created_at).toLocaleDateString()}
                    {t.last_used && ` · Last used ${new Date(t.last_used).toLocaleString()}`}
                  </div>
                </div>
              </div>
              <button
                onClick={() => revokeToken(t.id)}
                style={{
                  padding: '4px 12px', borderRadius: '4px', fontSize: '11px', fontWeight: 700,
                  background: 'rgba(239,68,68,0.1)', color: 'var(--error)',
                  border: '1px solid rgba(239,68,68,0.2)', cursor: 'pointer'
                }}
              >
                Revoke
              </button>
            </div>
          ))}
        </div>
      ) : (
        <p style={{ fontSize: '13px', color: 'var(--text-muted)', textAlign: 'center', padding: '10px' }}>
          No active tokens. Generate one to connect your GPU agent.
        </p>
      )}
    </div>
  );
};

/* ===== PROVIDER DASHBOARD TAB ===== */
const CHART_COLORS = ['#d4a037', '#f0c95c', '#b8860b', '#ffd700', '#e6b800', '#cc9900'];

const ProviderDashboard = ({ token }: { token: string | null }) => {
  const { providerStats, setProviderDays } = useDashboard();
  const [days, setDays] = useState(30);
  const [txFilter, setTxFilter] = useState<string>('all');
  const [isTxDropdownOpen, setIsTxDropdownOpen] = useState(false);

  const onDaysChange = (d: number) => {
    setDays(d);
    setProviderDays(d);
  };

  if (!providerStats) {
    return <div className="glass-card"><p style={{ color: 'var(--text-muted)', padding: '40px', textAlign: 'center' }}>Loading provider stats...</p></div>;
  }

  const { provider, consumer, wallet_balance, transactions } = providerStats;
  const filteredTx = txFilter === 'all' ? transactions : transactions.filter((t: any) => t.type === txFilter);

  // Custom tooltip for charts
  const ChartTooltip = ({ active, payload, label }: any) => {
    if (!active || !payload?.length) return null;
    return (
      <div style={{
        background: 'var(--bg-card)', border: '1px solid var(--border)',
        borderRadius: '8px', padding: '10px 14px', boxShadow: '0 8px 32px rgba(0,0,0,0.4)'
      }}>
        <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginBottom: '4px' }}>{label}</div>
        {payload.map((p: any, i: number) => (
          <div key={i} style={{ fontSize: '13px', fontWeight: 600, color: p.color }}>
            {p.name}: {typeof p.value === 'number' ? (p.name.includes('$') || p.name.includes('Earned') ? `$${p.value.toFixed(2)}` : p.value) : p.value}
          </div>
        ))}
      </div>
    );
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
      {/* --- Agent Token Management --- */}
      <AgentTokenManager token={token} />

      {/* --- Period Filter --- */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h3 style={{ margin: 0, color: 'var(--text-primary)' }}>Provider Analytics</h3>
        <div style={{ display: 'flex', gap: '6px' }}>
          {[7, 14, 30, 90].map(d => (
            <button
              key={d}
              onClick={() => onDaysChange(d)}
              style={{
                padding: '5px 12px', borderRadius: '6px', fontSize: '12px', fontWeight: 600, cursor: 'pointer',
                border: days === d ? '1px solid var(--accent)' : '1px solid var(--border)',
                background: days === d ? 'rgba(212,160,55,0.15)' : 'rgba(255,255,255,0.03)',
                color: days === d ? 'var(--accent)' : 'var(--text-muted)',
                transition: 'all 0.2s',
              }}
            >
              {d}d
            </button>
          ))}
        </div>
      </div>

      {/* --- Top KPI Cards --- */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))', gap: '16px' }}>
        <StatCard label="Total Earned" value={`$${provider.total_earnings.toFixed(2)}`} color="var(--success)" icon={TrendingUp} />
        <StatCard label={`Earned (${days}d)`} value={`$${provider.period_earnings.toFixed(2)}`} color="var(--accent)" icon={ArrowUpRight} />
        <StatCard label="Jobs Served" value={provider.total_jobs_served} sub={`${provider.period_jobs_served} in ${days}d`} icon={Cpu} />
        <StatCard label="Active Nodes" value={provider.active_nodes} sub={`${provider.total_nodes} total`} color="var(--success)" icon={Server} />
        <StatCard label="Total Spent" value={`$${consumer.total_spent.toFixed(2)}`} color="var(--error)" icon={ArrowDownRight} />
        <StatCard label="Balance" value={`$${wallet_balance.toFixed(2)}`} color="var(--accent)" icon={Wallet} />
      </div>

      {/* --- Earnings Chart --- */}
      <div className="glass-card">
        <div className="card-header">
          <h3>Earnings Over Time</h3>
          <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Last {days} days</span>
        </div>
        {provider.earnings_by_day.length > 0 ? (
          <div style={{ width: '100%', height: 280 }}>
            <ResponsiveContainer>
              <AreaChart data={provider.earnings_by_day} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="earningsGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#d4a037" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#d4a037" stopOpacity={0.0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                <XAxis dataKey="date" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} tickFormatter={(v) => v.slice(5)} />
                <YAxis tick={{ fill: 'var(--text-muted)', fontSize: 11 }} tickFormatter={(v) => `$${v}`} />
                <Tooltip content={<ChartTooltip />} />
                <Area type="monotone" dataKey="earned" name="Earned ($)" stroke="#d4a037" fillOpacity={1} fill="url(#earningsGrad)" strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        ) : (
          <div className="empty-state" style={{ padding: '60px 0' }}>
            <TrendingUp size={40} style={{ color: 'var(--accent)', opacity: 0.3 }} />
            <p>No earnings data yet. Start your agent to earn credits!</p>
          </div>
        )}
      </div>

      {/* --- Jobs per Day + Model Breakdown --- */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
        {/* Jobs per day bar chart */}
        <div className="glass-card">
          <div className="card-header"><h3>Jobs Served / Day</h3></div>
          {provider.earnings_by_day.length > 0 ? (
            <div style={{ width: '100%', height: 220 }}>
              <ResponsiveContainer>
                <BarChart data={provider.earnings_by_day} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                  <XAxis dataKey="date" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} tickFormatter={(v) => v.slice(5)} />
                  <YAxis tick={{ fill: 'var(--text-muted)', fontSize: 11 }} allowDecimals={false} />
                  <Tooltip content={<ChartTooltip />} />
                  <Bar dataKey="jobs" name="Jobs" fill="#d4a037" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="empty-state"><p>No data</p></div>
          )}
        </div>

        {/* Model breakdown pie */}
        <div className="glass-card">
          <div className="card-header"><h3>Model Breakdown</h3></div>
          {provider.model_breakdown.length > 0 ? (
            <div style={{ display: 'flex', alignItems: 'center', gap: '20px' }}>
              <div style={{ width: 160, height: 160 }}>
                <ResponsiveContainer>
                  <PieChart>
                    <Pie data={provider.model_breakdown} dataKey="jobs" nameKey="model" cx="50%" cy="50%" outerRadius={70} strokeWidth={0}>
                      {provider.model_breakdown.map((_: any, i: number) => (
                        <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip content={<ChartTooltip />} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {provider.model_breakdown.map((m: any, i: number) => (
                  <div key={m.model} style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <div style={{ width: 10, height: 10, borderRadius: '50%', background: CHART_COLORS[i % CHART_COLORS.length] }} />
                    <span style={{ fontSize: '12px', color: 'var(--text-primary)', flex: 1 }}>{m.model}</span>
                    <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>{m.jobs} jobs</span>
                    <span style={{ fontSize: '12px', color: 'var(--success)' }}>${m.earned.toFixed(2)}</span>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="empty-state"><p>No models served yet</p></div>
          )}
        </div>
      </div>

      {/* --- Transaction History --- */}
      <div className="glass-card">
        <div className="card-header">
          <h3>Transaction History</h3>
          <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
            <Filter size={14} style={{ color: 'var(--text-muted)' }} />
            <div style={{ position: 'relative' }}>
              <button
                aria-haspopup="listbox"
                aria-expanded={isTxDropdownOpen}
                onClick={() => setIsTxDropdownOpen(v => !v)}
                onBlur={(e) => {
                  // Close dropdown only when focus leaves the entire widget
                  if (!e.currentTarget.parentElement?.contains(e.relatedTarget as Node)) {
                    setIsTxDropdownOpen(false);
                  }
                }}
                onKeyDown={(e) => {
                  if (e.key === 'Escape') setIsTxDropdownOpen(false);
                }}
                style={{
                  display: 'flex', alignItems: 'center', gap: '8px',
                  background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border)',
                  color: 'var(--text-primary)', borderRadius: '6px', padding: '6px 12px', fontSize: '11px',
                  cursor: 'pointer', transition: 'all 0.2s'
                }}
              >
                {txFilter === 'all' ? 'All Transactions' : txFilter === 'earning' ? 'Earnings Only' : 'Spending Only'}
                <ChevronUp 
                  size={14} 
                  style={{ 
                    color: 'var(--text-muted)', 
                    transform: isTxDropdownOpen ? 'rotate(180deg)' : 'rotate(0deg)',
                    transition: 'transform 0.2s'
                  }} 
                />
              </button>
              
              {isTxDropdownOpen && (
                <div
                  role="listbox"
                  aria-label="Filter transactions"
                  style={{
                    position: 'absolute', top: 'calc(100% + 4px)', right: 0,
                    background: 'var(--bg-card)', border: '1px solid var(--border)',
                    borderRadius: '8px', padding: '6px', minWidth: '150px',
                    boxShadow: '0 10px 30px rgba(0,0,0,0.5)', zIndex: 50,
                    transition: 'all 0.2s cubic-bezier(0.16, 1, 0.3, 1)'
                  }}
                >
                  {[
                    { value: 'all', label: 'All Transactions' },
                    { value: 'earning', label: 'Earnings Only' },
                    { value: 'spending', label: 'Spending Only' }
                  ].map(opt => (
                    <button
                      key={opt.value}
                      role="option"
                      aria-selected={txFilter === opt.value}
                      onClick={() => {
                        setTxFilter(opt.value);
                        setIsTxDropdownOpen(false);
                      }}
                      onKeyDown={(e) => {
                        if (e.key === 'Escape') setIsTxDropdownOpen(false);
                      }}
                      className="dropdown-item"
                      style={{
                        width: '100%', textAlign: 'left', padding: '8px 12px',
                        background: 'transparent', border: 'none', borderRadius: '4px',
                        color: txFilter === opt.value ? 'var(--accent)' : 'var(--text-secondary)',
                        fontSize: '11px', cursor: 'pointer',
                        display: 'flex', alignItems: 'center', gap: '8px'
                      }}
                    >
                      {opt.label}
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
        {filteredTx.length > 0 ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', maxHeight: '350px', overflowY: 'auto' }}>
            {filteredTx.map((tx: any) => (
              <div key={tx.id} style={{
                display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                padding: '10px 12px', borderRadius: '8px',
                background: 'rgba(255,255,255,0.02)', border: '1px solid var(--border)'
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <div style={{
                    width: 28, height: 28, borderRadius: '50%',
                    background: tx.type === 'earning' ? 'rgba(34,197,94,0.15)' : 'rgba(239,68,68,0.15)',
                    display: 'flex', alignItems: 'center', justifyContent: 'center'
                  }}>
                    {tx.type === 'earning'
                      ? <ArrowUpRight size={14} style={{ color: 'var(--success)' }} />
                      : <ArrowDownRight size={14} style={{ color: 'var(--error)' }} />
                    }
                  </div>
                  <div>
                    <div style={{ fontSize: '13px', color: 'var(--text-primary)' }}>{tx.description}</div>
                    <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                      {new Date(tx.created_at).toLocaleString()}
                    </div>
                  </div>
                </div>
                <div style={{
                  fontSize: '14px', fontWeight: 700,
                  color: tx.type === 'earning' ? 'var(--success)' : 'var(--error)'
                }}>
                  {tx.type === 'earning' ? '+' : ''}{tx.amount > 0 ? `$${tx.amount.toFixed(2)}` : `-$${Math.abs(tx.amount).toFixed(2)}`}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="empty-state">
            <p>No transactions yet</p>
          </div>
        )}
      </div>
    </div>
  );
};


/* ===== PLAYGROUND / CHAT DASHBOARD ===== */
const PlaygroundDashboard = ({ token }: { token: string | null }) => {
  const { models, loading: loadingModels, sessions, setSessions, activeSessionId, setActiveSessionId, balance } = useDashboard();
  const [prompt, setPrompt] = useState('');
  const [selectedModel, setSelectedModel] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [activeJobId, setActiveJobId] = useState<number | null>(null);
  const [isModelDropdownOpen, setIsModelDropdownOpen] = useState(false);
  const [stream, setStream] = useState(false);

  const [editingSessionId, setEditingSessionId] = useState<string | null>(null);
  const [editSessionName, setEditSessionName] = useState('');
  const [hoveredSessionId, setHoveredSessionId] = useState<string | null>(null);

  // Auto-select first model if none selected
  useEffect(() => {
    if (!selectedModel && models.length > 0) {
      setSelectedModel(models[0].name);
    }
  }, [models, selectedModel]);

  // Clear activeJobId when the active job reaches a terminal state
  useEffect(() => {
    if (!activeJobId) return;
    const activeSession = sessions.find(s => s.id === activeSessionId) || sessions[0];
    if (!activeSession) return;
    const job = activeSession.jobs.find(j => j.id === activeJobId);
    if (job && (job.status === 'COMPLETED' || job.status === 'FAILED')) {
      setActiveJobId(null);
    }
  }, [sessions, activeJobId, activeSessionId]);

  const handleSubmit = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!prompt.trim() || !selectedModel || submitting || !!activeJobId) return;

    setSubmitting(true);
    try {
      let currentSessionId = activeSessionId;
      if (currentSessionId === 'default') {
        const res = await axios.post(`${API_URL}/api/computing/sessions/`, { name: prompt.slice(0, 30) }, {
          headers: { Authorization: `Bearer ${token}` }
        });
        currentSessionId = res.data.id;
        setSessions(prev => {
          const cleaned = prev.filter(s => s.id !== 'default');
          return [res.data, ...cleaned];
        });
        setActiveSessionId(currentSessionId);
      }

      const jobPayload = { prompt, model: selectedModel, chat_session_id: currentSessionId, stream };
      
      // Optimistic Update: Insert temporary pending job
      const tempId = -Date.now();
      setSessions(prev => prev.map(s => s.id === (currentSessionId as string) ? {
        ...s,
        jobs: [...(s.jobs || []), {
          id: tempId,
          status: 'PENDING',
          prompt,
          model: selectedModel,
          cost: stream ? '1.05' : '1.00',
          result: null,
          created_at: new Date().toISOString(),
          completed_at: null
        }]
      } : s));

      const response = await axios.post(
        `${API_URL}/api/computing/submit-job/`,
        jobPayload,
        { headers: { Authorization: `Bearer ${token}` } }
      );
      
      // Update the temp job with real ID
      setActiveJobId(response.data.job_id);
      setSessions(prev => prev.map(s => ({
        ...s,
        jobs: s.jobs.map(j => j.id === tempId ? { ...j, id: response.data.job_id } : j)
      })));
      setPrompt('');
    } catch (err: any) {
      const data = err.response?.data;
      const detail = data?.error || (data && typeof data === 'object' ? Object.values(data).flat().join(', ') : null);
      alert(`Error submitting job: ${detail || err.message}`);
    }
    setSubmitting(false);
  };

  const handleRenameSession = async (sessionId: string, newName: string) => {
    if (!newName.trim()) return;
    setSessions(prev => prev.map(s => s.id === sessionId ? { ...s, name: newName } : s));
    setEditingSessionId(null);
    if (sessionId === 'default') return;
    try {
      await axios.patch(
        `${API_URL}/api/computing/sessions/${sessionId}/`,
        { name: newName },
        { headers: { Authorization: `Bearer ${token}` } }
      );
    } catch (err) {
      console.error("Failed to rename session:", err);
    }
  };

  const handleNewChat = async () => {
    try {
      const response = await axios.post(
        `${API_URL}/api/computing/sessions/`,
        { name: 'New Chat' },
        { headers: { Authorization: `Bearer ${token}` } }
      );
      const createdSession = response.data;
      setSessions(prev => [{ id: createdSession.id, name: createdSession.name, jobs: [] }, ...prev]);
      setActiveSessionId(createdSession.id);
    } catch (err: any) {
      console.error("Failed to create new chat session:", err);
      alert(`Failed to create new chat: ${err.response?.data?.error || err.message}`);
    }
  };

  const activeSession = sessions.find(s => s.id === activeSessionId) || sessions[0];
  const chatJobs = [...(activeSession?.jobs || [])].sort((a, b) => a.id - b.id);
  
  return (
    <div className="playground-container" style={{
      display: 'flex', height: 'calc(100vh - 160px)', minHeight: '600px',
      background: 'var(--bg-card)', borderRadius: '12px',
      border: '1px solid var(--border)', overflow: 'hidden'
    }}>
      
      {/* Playground Sidebar (Sessions) */}
      <div style={{
        width: '260px', background: 'rgba(0,0,0,0.2)', borderRight: '1px solid var(--border)',
        display: 'flex', flexDirection: 'column'
      }}>
        <div style={{ padding: '16px' }}>
          <button
            onClick={handleNewChat}
            style={{
              width: '100%', display: 'flex', alignItems: 'center', gap: '8px',
              padding: '10px 16px', background: 'var(--accent)', color: 'var(--bg-primary)',
              border: 'none', borderRadius: '8px', fontWeight: 600, cursor: 'pointer',
              transition: 'opacity 0.2s'
            }}
          >
            <Plus size={18} /> New Chat
          </button>
        </div>
        
        <div style={{ flex: 1, overflowY: 'auto', padding: '0 16px 16px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
          <div style={{ fontSize: '11px', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.5px', marginBottom: '8px', marginTop: '8px' }}>
            Recent Sessions
          </div>
          {sessions.map(session => (
            <div 
              key={session.id} 
              style={{ position: 'relative', display: 'flex', width: '100%' }}
              onMouseEnter={() => setHoveredSessionId(session.id)}
              onMouseLeave={() => setHoveredSessionId(null)}
            >
              <button
                onClick={() => {
                  if (activeSessionId !== session.id) setActiveSessionId(session.id);
                }}
                style={{
                  display: 'flex', alignItems: 'center', gap: '10px',
                  padding: '10px', borderRadius: '8px', width: '100%', textAlign: 'left',
                  background: activeSessionId === session.id ? 'var(--accent-dim)' : 'transparent',
                  border: activeSessionId === session.id ? '1px solid rgba(212,160,55,0.3)' : '1px solid transparent',
                  color: activeSessionId === session.id ? 'var(--accent)' : 'var(--text-primary)',
                  cursor: 'pointer', transition: 'all 0.2s', overflow: 'hidden'
                }}
              >
                <MessageSquare size={16} style={{ flexShrink: 0, color: activeSessionId === session.id ? 'var(--accent)' : 'var(--text-muted)' }} />
                {editingSessionId === session.id ? (
                  <div style={{ display: 'flex', alignItems: 'center', flex: 1, gap: '6px', minWidth: 0, overflow: 'hidden' }}>
                    <input
                      autoFocus
                      value={editSessionName}
                      onChange={e => setEditSessionName(e.target.value)}
                      onBlur={() => handleRenameSession(session.id, editSessionName || session.name)}
                      onKeyDown={e => {
                        if (e.key === 'Enter') {
                          e.preventDefault();
                          e.stopPropagation();
                          e.currentTarget.blur();
                        }
                      }}
                      style={{
                        background: 'rgba(255,255,255,0.05)',
                        border: '1px solid var(--border-accent, rgba(255,255,255,0.1))',
                        color: 'var(--text-primary)',
                        outline: 'none',
                        flex: 1,
                        minWidth: 0,
                        fontSize: '13px',
                        padding: '4px 8px',
                        boxShadow: 'inset 0 1px 3px rgba(0,0,0,0.2)',
                        width: '100%'
                      }}
                      onClick={(e) => e.stopPropagation()}
                    />
                    <div
                      onMouseDown={(e) => {
                        e.preventDefault();
                        e.stopPropagation();
                        handleRenameSession(session.id, editSessionName || session.name);
                      }}
                      style={{ 
                        padding: '4px', display: 'flex', alignItems: 'center', justifyContent: 'center',
                        borderRadius: '4px', background: 'rgba(34,197,94,0.15)', cursor: 'pointer',
                        color: 'var(--success)', flexShrink: 0
                      }}
                      title="Save chat name"
                    >
                      <Check size={14} />
                    </div>
                  </div>
                ) : (
                  <div style={{ display: 'flex', flex: 1, alignItems: 'center', justifyContent: 'space-between', overflow: 'hidden' }}>
                    <div 
                      style={{ whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', fontSize: '13px', flex: 1, paddingRight: '8px' }}
                    >
                      {session.name}
                    </div>
                    {hoveredSessionId === session.id && (
                      <div 
                        onClick={(e) => {
                          e.stopPropagation();
                          setEditingSessionId(session.id);
                          setEditSessionName(session.name);
                        }}
                        style={{ 
                          padding: '4px', display: 'flex', alignItems: 'center', justifyContent: 'center',
                          borderRadius: '4px', background: 'rgba(255,255,255,0.1)', cursor: 'pointer'
                        }}
                        title="Edit chat name"
                      >
                        <Pencil size={12} />
                      </div>
                    )}
                  </div>
                )}
              </button>
            </div>
          ))}
        </div>
      </div>

      {/* Main Chat Area */}
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', position: 'relative' }}>
        
        {/* Chat Messages */}
        <div style={{
          flex: 1, overflowY: 'auto', padding: '24px',
          display: 'flex', flexDirection: 'column', gap: '24px'
        }}>
          {chatJobs.length === 0 ? (
            <div className="empty-state" style={{ height: '100%' }}>
              <Zap size={48} style={{ color: 'var(--accent)', opacity: 0.3, marginBottom: '16px' }} />
              <h3 style={{ color: 'var(--text-primary)', marginBottom: '8px' }}>Send a message</h3>
              <p style={{ maxWidth: '400px', textAlign: 'center', lineHeight: '1.6' }}>
                Select a model from the dropdown above and start a new conversation with the decentralized GPU network.
              </p>
            </div>
          ) : (
            chatJobs.map(job => (
              <React.Fragment key={job.id}>
                {/* User Prompt */}
                <div style={{ display: 'flex', gap: '16px', flexDirection: 'row-reverse' }}>
                  <div style={{
                    width: '36px', height: '36px', borderRadius: '50%',
                    background: 'var(--bg-secondary)', display: 'flex',
                    alignItems: 'center', justifyContent: 'center', flexShrink: 0
                  }}>
                    <User size={18} style={{ color: 'var(--text-muted)' }} />
                  </div>
                  <div style={{
                    background: 'var(--accent-dim)', padding: '12px 16px',
                    borderRadius: '16px 4px 16px 16px', color: 'var(--text-primary)',
                    maxWidth: '75%', fontSize: '14px', lineHeight: '1.5',
                    border: '1px solid rgba(212,160,55,0.2)'
                  }}>
                    {job.prompt}
                  </div>
                </div>

                {/* AI Response */}
                <div style={{ display: 'flex', gap: '16px' }}>
                  <div style={{
                    width: '36px', height: '36px', borderRadius: '4px',
                    background: 'var(--accent)', display: 'flex',
                    alignItems: 'center', justifyContent: 'center', flexShrink: 0
                  }}>
                    <Zap size={20} style={{ color: 'var(--bg-primary)' }} />
                  </div>
                  <div style={{
                    background: 'rgba(255,255,255,0.03)', padding: '16px',
                    borderRadius: '4px 16px 16px 16px', color: 'var(--text-primary)',
                    maxWidth: '85%', fontSize: '14px', lineHeight: '1.6',
                    border: '1px solid var(--border)', flex: 1
                  }}>
                    {job.status === 'PENDING' && (
                      <div className="thinking-container">
                        <span className="thinking-dot"></span>
                        <span className="thinking-dot"></span>
                        <span className="thinking-dot"></span>
                      </div>
                    )}
                    {job.status === 'RUNNING' && !job.streamed_text && (
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--accent)' }}>
                        <Loader2 size={16} className="spin" />
                        Generating response...
                      </div>
                    )}
                    {job.status === 'FAILED' && (
                      <div style={{ color: 'var(--error)' }}>
                        <strong>Error:</strong> {job.result?.error || 'Job failed to complete'}
                      </div>
                    )}
                    {(job.streamed_text || job.result?.output) && (
                      <div style={{ whiteSpace: 'pre-wrap' }}>{job.result?.output || job.streamed_text}</div>
                    )}
                    <div style={{
                      display: 'flex', gap: '12px', marginTop: '12px',
                      fontSize: '11px', color: 'var(--text-muted)'
                    }}>
                      <span>Model: {job.model}</span>
                      <span>Cost: ${job.cost || '1.00'}</span>
                      {job.status === 'COMPLETED' && <span>✅ Completed</span>}
                    </div>
                  </div>
                </div>
              </React.Fragment>
            ))
          )}
        </div>

        {/* Chat Input */}
        <div style={{ padding: '20px', background: 'var(--bg-secondary)', borderTop: '1px solid var(--border)' }}>
          <form 
            onSubmit={handleSubmit}
            style={{
              display: 'flex', flexDirection: 'column', gap: '8px',
              background: 'var(--bg-card)', padding: '12px', 
              borderRadius: '12px', border: '1px solid var(--border)',
              boxShadow: '0 4px 20px rgba(0,0,0,0.2)'
            }}
          >
            <div style={{ display: 'flex', gap: '12px', alignItems: 'flex-end', position: 'relative' }}>
              <textarea
                value={prompt}
                onChange={e => setPrompt(e.target.value)}
                placeholder="Message the network..."
                style={{
                  flex: 1, background: 'transparent', border: 'none',
                  color: 'var(--text-primary)', padding: '8px 12px',
                  fontSize: '15px', resize: 'none', height: '44px',
                  maxHeight: '200px', outline: 'none', fontFamily: 'var(--font-body)',
                  lineHeight: '1.5'
                }}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    handleSubmit();
                  }
                }}
              />
              
              {/* Custom Model Dropdown */}
              <div 
                style={{ position: 'relative' }} 
                onMouseEnter={() => setIsModelDropdownOpen(true)}
                onMouseLeave={() => setIsModelDropdownOpen(false)}
              >
                <button
                  type="button"
                  onClick={() => setIsModelDropdownOpen(!isModelDropdownOpen)}
                  disabled={loadingModels || models.length === 0}
                  style={{
                    display: 'flex', alignItems: 'center', gap: '6px',
                    background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border)',
                    borderRadius: '8px', padding: '10px 14px',
                    color: 'var(--text-primary)', fontSize: '13px', fontWeight: 500,
                    cursor: (loadingModels || models.length === 0) ? 'not-allowed' : 'pointer',
                    transition: 'all 0.2s', height: '44px', whiteSpace: 'nowrap'
                  }}
                >
                  <Zap size={16} style={{ color: 'var(--accent)' }} />
                  <span className="hidden-mobile">
                    {loadingModels ? 'Loading...' : (selectedModel || 'Select Model')}
                  </span>
                  <ChevronUp size={16} style={{ color: 'var(--text-muted)', marginLeft: '4px', transform: isModelDropdownOpen ? 'rotate(180deg)' : 'none', transition: 'transform 0.2s' }} />
                </button>

                {/* Dropdown Menu Wrapper with Invisible Bridge */}
                {models.length > 0 && (
                  <div style={{
                    position: 'absolute', bottom: '100%', left: 0,
                    paddingBottom: '8px', zIndex: 100, // Provides 8px invisible hit area gap bridge
                    opacity: isModelDropdownOpen ? 1 : 0,
                    visibility: isModelDropdownOpen ? 'visible' : 'hidden',
                    transform: isModelDropdownOpen ? 'translateY(0)' : 'translateY(10px)',
                    transition: 'all 0.2s cubic-bezier(0.16, 1, 0.3, 1)',
                    pointerEvents: isModelDropdownOpen ? 'auto' : 'none'
                  }}>
                    {/* Actual visible dropdown menu */}
                    <div style={{
                      width: 'max-content', minWidth: '240px',
                      background: 'var(--bg-primary)', border: '1px solid var(--border)',
                      borderRadius: '12px', padding: '8px',
                      boxShadow: '0 8px 32px rgba(0,0,0,0.8)',
                      display: 'flex', flexDirection: 'column', gap: '4px'
                    }}>
                    <div style={{ fontSize: '11px', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.5px', padding: '4px 8px', marginBottom: '4px' }}>
                      Available Models
                    </div>
                    {models.map(m => (
                      <button
                        key={m.name}
                        type="button"
                        className="dropdown-item"
                        onClick={() => {
                          setSelectedModel(m.name);
                          setIsModelDropdownOpen(false);
                        }}
                        style={{
                          display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                          padding: '10px 12px', borderRadius: '8px',
                          background: selectedModel === m.name ? 'var(--accent-dim)' : 'transparent',
                          border: 'none', color: selectedModel === m.name ? 'var(--accent)' : 'var(--text-primary)',
                          cursor: 'pointer', textAlign: 'left', transition: 'background 0.2s'
                        }}
                      >
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '2px' }}>
                          <span style={{ fontWeight: 600, fontSize: '13px' }}>{m.name}</span>
                          <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>{m.num_providers} node{m.num_providers > 1 ? 's' : ''} active</span>
                        </div>
                        <span style={{ fontSize: '12px', fontWeight: 600, color: 'var(--success)' }}>$1.00</span>
                      </button>
                    ))}
                    </div>
                  </div>
                )}
              </div>

              {/* Stream Toggle */}
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px', padding: '0 8px' }}>
                <label className="switch">
                  <input 
                    type="checkbox" 
                    id="stream-toggle" 
                    checked={stream} 
                    onChange={(e) => setStream(e.target.checked)}
                  />
                  <span className="slider"></span>
                </label>
                <label htmlFor="stream-toggle" style={{ fontSize: '12px', color: 'var(--text-muted)', cursor: 'pointer', userSelect: 'none' }}>
                  Stream Response (+5%)
                </label>
              </div>

              {/* Submit Button */}
              <button
                type="submit"
                disabled={submitting || !!activeJobId || !prompt.trim() || models.length === 0}
                style={{
                  background: (submitting || !!activeJobId || !prompt.trim() || models.length === 0) 
                    ? 'rgba(255,255,255,0.1)' : 'var(--accent)',
                  color: (submitting || !!activeJobId || !prompt.trim() || models.length === 0) 
                    ? 'rgba(255,255,255,0.3)' : 'var(--bg-primary)',
                  border: 'none', borderRadius: '8px', padding: '0 16px', height: '44px',
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  cursor: (submitting || !!activeJobId || !prompt.trim() || models.length === 0) ? 'not-allowed' : 'pointer',
                  transition: 'all 0.2s', fontWeight: 600, fontSize: '13px'
                }}
              >
                {(submitting || !!activeJobId) ? <Loader2 size={18} className="spin" /> : <Send size={18} />}
              </button>
            </div>
          </form>
          <div style={{ textAlign: 'center', fontSize: '11px', color: 'var(--text-muted)', marginTop: '8px' }}>
            Inference is powered by the decentralized GPU Connect network. Costs ($1.00/job) are automatically deducted. Available Balance: <strong style={{color: 'var(--accent)'}}>${balance?.toFixed(2) || '0.00'}</strong>
          </div>
        </div>
      </div>
    </div>
  );
};

/* ===== MAIN DASHBOARD ===== */
export const Dashboard: React.FC = () => {
  const { user, token, logout } = useAuth();
  const { balance, setActiveSessionId } = useDashboard();
  const [activeTab, setActiveTab] = useState(() => {
    const params = new URLSearchParams(window.location.search);
    return params.get('tab') || 'overview';
  });

  if (!user) return <div style={{ padding: '100px', textAlign: 'center', color: 'var(--text-muted)' }}>Loading...</div>;

  return (
    <div className="dashboard-container">
      <aside className="dashboard-sidebar">
        <div className="sidebar-nav">
          <SidebarItem icon={LayoutDashboard} label="Overview" active={activeTab === 'overview'} onClick={() => setActiveTab('overview')} />
          <SidebarItem icon={MessageSquare} label="Playground" active={activeTab === 'playground'} onClick={() => setActiveTab('playground')} />
          <SidebarItem icon={TrendingUp} label="Provider" active={activeTab === 'provider'} onClick={() => setActiveTab('provider')} />
          <SidebarItem icon={Wallet} label="Wallet" active={activeTab === 'wallet'} onClick={() => setActiveTab('wallet')} />
          <SidebarItem icon={Server} label="Network" active={activeTab === 'network'} onClick={() => setActiveTab('network')} />
        </div>
        <div className="sidebar-footer">
          <div className="user-info">
            <div className="user-avatar">{user.username[0].toUpperCase()}</div>
            <div className="user-details">
              <span className="user-name">{user.username}</span>
              <span className="user-role">{user.role}</span>
            </div>
          </div>
          <button className="btn-logout" onClick={logout}>Sign Out</button>
        </div>
      </aside>

      <main className="dashboard-content">
        <header className="dashboard-header">
          <h2>
            <span style={{ color: 'var(--text-muted)' }}>Dashboard /</span>{' '}
            <span className="text-gold">{activeTab.charAt(0).toUpperCase() + activeTab.slice(1)}</span>
          </h2>
        </header>

        {activeTab !== 'playground' && (
          <div className="dashboard-grid">
            <WalletCard balance={balance || 0} onRefresh={() => {}} />

            <StatCard label="Credits Earned" value={`$${Math.max(0, (balance || 0) - 100 + (100 - (balance || 0) < 0 ? 0 : 100 - (balance || 0))).toFixed(0)}`} sub="from providing" color="var(--success)" icon={TrendingUp} />

            <StatCard label="Cost Per Job" value="$1.00" sub="per inference" />
          </div>
        )}

        <div className="dashboard-grid">
          <div className="grid-full-width">
            {activeTab === 'overview' && (
              <div className="overview-grid">
                <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
                  <NodesPanel />
                  <LiveModels />
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
                  <RecentChats onSelectChat={(id) => { setActiveSessionId(id); setActiveTab('playground'); }} />
                </div>
              </div>
            )}

            {activeTab === 'playground' && (
              <PlaygroundDashboard token={token} />
            )}

            {activeTab === 'provider' && (
              <ProviderDashboard token={token} />
            )}

            {activeTab === 'wallet' && (
              <div className="glass-card">
                <h3>Wallet Details</h3>
                <div style={{ display: 'flex', gap: '40px', marginTop: '20px' }}>
                  <div>
                    <div style={{ fontSize: '12px', color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '4px' }}>Current Balance</div>
                    <div style={{ fontSize: '2rem', fontWeight: 700, color: 'var(--accent)' }}>${(balance || 0).toFixed(2)}</div>
                  </div>
                  <div>
                    <div style={{ fontSize: '12px', color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '4px' }}>Starting Balance</div>
                    <div style={{ fontSize: '2rem', fontWeight: 700, color: 'var(--text-primary)' }}>$100.00</div>
                  </div>
                </div>
                <p style={{ color: 'var(--text-muted)', fontSize: '13px', marginTop: '16px' }}>
                  Each inference job costs 1.00 credit. Providers earn $0.80 per completed job. Credits are deducted on submission.
                </p>
              </div>
            )}

            {activeTab === 'network' && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
                <NodesPanel />
                <LiveModels />
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  );
};

'use client';

interface TabsProps {
  activeTab: 'awaiting' | 'queued' | 'sent';
  onChange: (tab: 'awaiting' | 'queued' | 'sent') => void;
}

export default function Tabs({ activeTab, onChange }: TabsProps) {
  const tabs = [
    { id: 'awaiting', label: '📋 Awaiting Phone', color: 'blue' },
    { id: 'queued', label: '⏳ Queued', color: 'yellow' },
    { id: 'sent', label: '✓ Sent', color: 'green' },
  ] as const;

  return (
    <div className="flex gap-2 border-b border-gray-200">
      {tabs.map((tab) => {
        const isActive = activeTab === tab.id;
        const colorClasses = {
          blue: isActive ? 'border-blue-500 text-blue-600' : 'border-transparent text-gray-600 hover:text-gray-900',
          yellow: isActive ? 'border-yellow-500 text-yellow-600' : 'border-transparent text-gray-600 hover:text-gray-900',
          green: isActive ? 'border-green-500 text-green-600' : 'border-transparent text-gray-600 hover:text-gray-900',
        };

        return (
          <button
            key={tab.id}
            onClick={() => onChange(tab.id)}
            className={`px-4 py-3 font-medium text-sm border-b-2 transition ${colorClasses[tab.color]}`}
          >
            {tab.label}
          </button>
        );
      })}
    </div>
  );
}

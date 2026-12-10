import { LiveFeed } from '../components/LiveFeed';
import { MissionMap } from '../components/MissionMap';
import { CommLinkHealth } from '../components/CommLinkHealth';
import { DetectionsTable } from '../components/DetectionsTable';

export function Dashboard() {
  return (
    <div className="h-full flex flex-col gap-4 lg:gap-6 max-w-[1600px] mx-auto">
      {/* Top Row: Video, Map, Link/Telemetry */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 lg:gap-6 lg:h-[55%] shrink-0">
        <LiveFeed />
        <MissionMap />
        <CommLinkHealth />
      </div>

      {/* Bottom Row: Detections Table */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 lg:gap-6 flex-1 min-h-[400px] lg:min-h-0 overflow-hidden">
        <div className="lg:col-span-12 panel-card overflow-hidden flex flex-col">
          <DetectionsTable />
        </div>
      </div>
    </div>
  );
}

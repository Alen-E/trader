'use client';

export default function ActivityCard() {
  return (
    <div className="trading-card">
      <h3 className="text-lg font-semibold mb-4">Recent Activity</h3>
      <div className="space-y-3">
        <div className="flex items-center justify-between p-3 bg-muted rounded-lg">
          <div>
            <p className="font-medium">Account created</p>
            <p className="text-sm text-muted-foreground">Today at 10:30 AM</p>
          </div>
          <span className="text-sm bg-green-100 text-green-900 dark:bg-green-900 dark:text-green-100 px-3 py-1 rounded-full">
            SUCCESS
          </span>
        </div>
      </div>
    </div>
  );
}

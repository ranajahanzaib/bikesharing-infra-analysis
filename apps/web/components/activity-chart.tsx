"use client";

import type { Station } from "@/lib/types";
import type { EChartsOption } from "echarts";
import dynamic from "next/dynamic";
import { useMemo } from "react";

const ECharts = dynamic(() => import("echarts-for-react"), { ssr: false });

export function ActivityChart({ stations }: { stations: Station[] }) {
  const option = useMemo<EChartsOption>(
    () => ({
      animation: false,
      grid: { top: 17, right: 40, bottom: 34, left: 43 },
      tooltip: {
        trigger: "axis",
        backgroundColor: "#15231f",
        borderColor: "#32463d",
        textStyle: { color: "#e6eee9", fontSize: 10 },
        valueFormatter: (value) => String(value),
      },
      legend: {
        top: 0,
        right: 0,
        textStyle: { color: "#98a69e", fontSize: 8 },
        itemWidth: 9,
        itemHeight: 7,
      },
      xAxis: {
        type: "category",
        data: stations.map((station) => station.id),
        axisLabel: { color: "#98a69e", fontSize: 8 },
        axisLine: { lineStyle: { color: "#33463e" } },
        axisTick: { show: false },
      },
      yAxis: [
        {
          type: "value",
          name: "trips",
          nameTextStyle: {
            color: "#9aa89f",
            fontSize: 8,
            padding: [0, 0, 0, -14],
          },
          axisLabel: { color: "#839188", fontSize: 8 },
          splitLine: { lineStyle: { color: "#283a34", type: "dashed" } },
        },
        {
          type: "value",
          name: "km",
          nameTextStyle: {
            color: "#9aa89f",
            fontSize: 8,
            padding: [0, -10, 0, 0],
          },
          axisLabel: { color: "#839188", fontSize: 8 },
          splitLine: { show: false },
        },
      ],
      series: [
        {
          name: "Illustrative trips",
          type: "bar",
          data: stations.map((station) => station.trips),
          yAxisIndex: 0,
          barMaxWidth: 14,
          itemStyle: { color: "#c0ed82", borderRadius: [2, 2, 0, 0] },
        },
        {
          name: "Demo km",
          type: "line",
          data: stations.map((station) => station.protected_km),
          yAxisIndex: 1,
          symbolSize: 4,
          lineStyle: { color: "#60d8bc", width: 2 },
          itemStyle: { color: "#60d8bc" },
        },
      ],
    }),
    [stations],
  );

  if (stations.length === 0) {
    return <div className="empty-state">No stations match these filters.</div>;
  }

  return (
    <div
      className="chart-wrap"
      role="img"
      aria-label="Illustrative trips and protected infrastructure values by synthetic station. The measures use separate axes."
    >
      <ECharts
        option={option}
        notMerge
        lazyUpdate
        style={{ width: "100%", height: "100%" }}
      />
    </div>
  );
}

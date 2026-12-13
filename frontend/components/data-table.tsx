import { EmptyState } from "@/components/states";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { renderValue, titleCase } from "@/lib/utils";
import type { Row } from "@/services/types";

export function DataTable({
  rows,
  columns,
  emptyLabel = "No records.",
  maxRows,
}: {
  rows: Row[];
  columns?: string[];
  emptyLabel?: string;
  maxRows?: number;
}) {
  if (!rows.length) return <EmptyState label={emptyLabel} />;
  const cols = columns ?? Object.keys(rows[0]).slice(0, 10);
  const visible = maxRows ? rows.slice(0, maxRows) : rows;
  return (
    <Table>
      <TableHeader>
        <TableRow>
          {cols.map((column) => (
            <TableHead key={column}>{titleCase(column)}</TableHead>
          ))}
        </TableRow>
      </TableHeader>
      <TableBody>
        {visible.map((row, index) => (
          <TableRow key={index}>
            {cols.map((column) => (
              <TableCell key={column} className="max-w-[320px] truncate" title={renderValue(row[column])}>
                {renderValue(row[column])}
              </TableCell>
            ))}
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}

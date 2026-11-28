use polars::prelude::*;
use std::{env, error::Error, path::PathBuf};

fn main() -> Result<(), Box<dyn Error>> {
    let input = env::args_os()
        .nth(1)
        .map(PathBuf::from)
        .ok_or("usage: veloatlas-trip-processor <csv-file>")?;

    let frame = CsvReadOptions::default()
        .with_has_header(true)
        .try_into_reader_with_file_path(Some(input.clone()))?
        .finish()?;

    let columns: Vec<String> = frame
        .get_column_names()
        .iter()
        .map(|name| name.as_str().to_owned())
        .collect();
    let report = serde_json::json!({
        "input": input.file_name().and_then(|name| name.to_str()).unwrap_or("input.csv"),
        "record_count": frame.height(),
        "column_count": frame.width(),
        "columns": columns,
        "processing_status": "inspected",
        "warnings": [
            "No trip fields are inferred or normalized by this command.",
            "No trip metrics or observed research results are computed."
        ]
    });
    println!("{}", serde_json::to_string_pretty(&report)?);
    Ok(())
}

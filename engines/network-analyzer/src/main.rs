use petgraph::unionfind::UnionFind;
use serde::{Deserialize, Serialize};
use std::{collections::BTreeMap, env, error::Error, fs};

#[derive(Deserialize)]
struct Input {
    source_snapshot: String,
    analysis_version: String,
    nodes: Vec<String>,
    edges: Vec<[String; 2]>,
}

#[derive(Debug, Serialize)]
struct Component {
    id: usize,
    node_count: usize,
    nodes: Vec<String>,
}

#[derive(Debug, Serialize)]
struct Output {
    source_snapshot: String,
    analysis_version: String,
    evidence_quality: &'static str,
    component_count: usize,
    components: Vec<Component>,
    warnings: [&'static str; 2],
}

fn analyze(input: Input) -> Result<Output, String> {
    let mut node_ids = BTreeMap::new();
    for (index, node) in input.nodes.iter().enumerate() {
        if node_ids.insert(node.clone(), index).is_some() {
            return Err(format!("duplicate node identifier: {node}"));
        }
    }

    let mut sets = UnionFind::new(input.nodes.len());
    for [from, to] in input.edges {
        let a = *node_ids
            .get(&from)
            .ok_or_else(|| format!("edge references unknown node: {from}"))?;
        let b = *node_ids
            .get(&to)
            .ok_or_else(|| format!("edge references unknown node: {to}"))?;
        sets.union(a, b);
    }

    let mut groups: BTreeMap<usize, Vec<String>> = BTreeMap::new();
    for (index, node) in input.nodes.into_iter().enumerate() {
        groups.entry(sets.find(index)).or_default().push(node);
    }
    let mut members: Vec<Vec<String>> = groups.into_values().collect();
    for component in &mut members {
        component.sort();
    }
    members.sort_by(|left, right| left[0].cmp(&right[0]));
    let components: Vec<Component> = members
        .into_iter()
        .enumerate()
        .map(|(id, nodes)| Component {
            id,
            node_count: nodes.len(),
            nodes,
        })
        .collect();

    Ok(Output {
        source_snapshot: input.source_snapshot,
        analysis_version: input.analysis_version,
        evidence_quality: "derived_topology",
        component_count: components.len(),
        components,
        warnings: [
            "Connected components describe graph topology, not route convenience or safety.",
            "Provide a versioned source snapshot; this tool does not acquire or classify infrastructure.",
        ],
    })
}

fn main() -> Result<(), Box<dyn Error>> {
    let path = env::args()
        .nth(1)
        .ok_or("usage: veloatlas-network-analyzer <network.json>")?;
    let input: Input = serde_json::from_slice(&fs::read(path)?)?;
    let output = analyze(input).map_err(std::io::Error::other)?;
    println!("{}", serde_json::to_string_pretty(&output)?);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::{analyze, Input};

    #[test]
    fn computes_components_and_keeps_isolates() {
        let output = analyze(Input {
            source_snapshot: "test-snapshot".into(),
            analysis_version: "test-1".into(),
            nodes: vec!["a".into(), "b".into(), "isolate".into()],
            edges: vec![["a".into(), "b".into()]],
        })
        .unwrap();
        assert_eq!(output.component_count, 2);
        assert_eq!(output.components[0].node_count, 2);
        assert_eq!(output.components[1].nodes, ["isolate"]);
    }

    #[test]
    fn rejects_unknown_edge_endpoints() {
        let result = analyze(Input {
            source_snapshot: "test-snapshot".into(),
            analysis_version: "test-1".into(),
            nodes: vec!["a".into()],
            edges: vec![["a".into(), "missing".into()]],
        });
        assert!(result.unwrap_err().contains("unknown node"));
    }
}

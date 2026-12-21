use std::ops::Deref;
use std::str::FromStr;

use ahash::AHashMap;
use serde::{Deserialize, Deserializer, Serialize, Serializer};

#[derive(Debug, Clone, Default, Serialize, Deserialize, PartialEq, Eq, Hash)]
pub struct Shape {
    pub lanes_base: usize,
    pub lanes_mult: Option<String>,
}
#[cfg(feature = "lira_egglog")]
impl egglog_core_relations::BaseValue for Shape {}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum StmtKind {
    Input,
    Output,
    Const,
    DynConst,
    Op,
    OpG,
    FoldOp,
    ScanOp,
    Env,
    CondEnv,
    Snippet,
    Index,
    Broadcast,
    ExtractFirst,
    ExtendZero,
    ExtendOnes,
    Gather,
    Cvi,
    Read,
    Write,
    CondWrite,
    SysRegRead,
    CondSysRegRead,
    SysRegWrite,
    CondSysRegWrite,
    CondPCRead,
    CondPCWrite,
    String,
    Whitespace,
    DynString,
    TableStr,
    Format,
}

impl StmtKind {
    pub fn as_str(self) -> &'static str {
        match self {
            StmtKind::Input => "input",
            StmtKind::Output => "output",
            StmtKind::Const => "const",
            StmtKind::DynConst => "dyn_const",
            StmtKind::Op => "op",
            StmtKind::OpG => "op.g",
            StmtKind::FoldOp => "fold.op",
            StmtKind::ScanOp => "scan.op",
            StmtKind::Env => "env",
            StmtKind::CondEnv => "cond.env",
            StmtKind::Snippet => "snippet",
            StmtKind::Index => "index",
            StmtKind::Broadcast => "broadcast",
            StmtKind::ExtractFirst => "extract_first",
            StmtKind::ExtendZero => "extend_zero",
            StmtKind::ExtendOnes => "extend_ones",
            StmtKind::Gather => "gather",
            StmtKind::Cvi => "cvi",
            StmtKind::Read => "read",
            StmtKind::Write => "write",
            StmtKind::CondWrite => "cond.write",
            StmtKind::SysRegRead => "sys_reg.read",
            StmtKind::CondSysRegRead => "cond.sys_reg.read",
            StmtKind::SysRegWrite => "sys_reg.write",
            StmtKind::CondSysRegWrite => "cond.sys_reg.write",
            StmtKind::CondPCRead => "cond.pc.read",
            StmtKind::CondPCWrite => "cond.pc.write",
            StmtKind::String => "string",
            StmtKind::Whitespace => "whitespace",
            StmtKind::DynString => "dyn_string",
            StmtKind::TableStr => "table_str",
            StmtKind::Format => "format",
        }
    }
}

impl FromStr for StmtKind {
    type Err = anyhow::Error;

    fn from_str(s: &str) -> Result<Self, Self::Err> {
        Ok(match s {
            "input" => StmtKind::Input,
            "output" => StmtKind::Output,
            "const" => StmtKind::Const,
            "dyn_const" => StmtKind::DynConst,
            "op" => StmtKind::Op,
            "op.g" => StmtKind::OpG,
            "fold.op" => StmtKind::FoldOp,
            "scan.op" => StmtKind::ScanOp,
            "env" => StmtKind::Env,
            "cond.env" => StmtKind::CondEnv,
            "snippet" => StmtKind::Snippet,
            "index" => StmtKind::Index,
            "broadcast" => StmtKind::Broadcast,
            "extract_first" => StmtKind::ExtractFirst,
            "extend_zero" => StmtKind::ExtendZero,
            "extend_ones" => StmtKind::ExtendOnes,
            "gather" => StmtKind::Gather,
            "cvi" => StmtKind::Cvi,
            "read" => StmtKind::Read,
            "write" => StmtKind::Write,
            "cond.write" => StmtKind::CondWrite,
            "sys_reg.read" => StmtKind::SysRegRead,
            "cond.sys_reg.read" => StmtKind::CondSysRegRead,
            "sys_reg.write" => StmtKind::SysRegWrite,
            "cond.sys_reg.write" => StmtKind::CondSysRegWrite,
            "cond.pc.read" => StmtKind::CondPCRead,
            "cond.pc.write" => StmtKind::CondPCWrite,
            "string" => StmtKind::String,
            "whitespace" => StmtKind::Whitespace,
            "dyn_string" => StmtKind::DynString,
            "table_str" => StmtKind::TableStr,
            "format" => StmtKind::Format,
            other => anyhow::bail!("unknown statement kind: {}", other),
        })
    }
}

impl std::fmt::Display for StmtKind {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(self.as_str())
    }
}

impl Serialize for StmtKind {
    fn serialize<S: Serializer>(&self, serializer: S) -> Result<S::Ok, S::Error> {
        serializer.serialize_str(self.as_str())
    }
}

impl<'de> Deserialize<'de> for StmtKind {
    fn deserialize<D: Deserializer<'de>>(deserializer: D) -> Result<Self, D::Error> {
        let s = String::deserialize(deserializer)?;
        s.parse().map_err(serde::de::Error::custom)
    }
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct Statement {
    pub shape: Shape,
    pub outputs: Vec<String>,
    pub outputs_types: Vec<usize>,
    pub kind: StmtKind,
    pub specifier: String,
    pub inputs: Vec<String>,
}

#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct StatementSeq {
    stmts: Vec<Statement>,
    stmts_index: AHashMap<String, usize>,
}

impl Shape {
    pub fn new(lanes_base: usize, lanes_mult: Option<String>) -> Self {
        Self {
            lanes_base,
            lanes_mult,
        }
    }
    pub fn new_scalar() -> Self {
        Self::new(1, None)
    }
    pub fn new_dyn(base: usize, mult: impl ToString) -> Self {
        Self::new(base, Some(mult.to_string()))
    }
    pub fn is_scalar(&self) -> bool {
        self.lanes_base == 1 && self.lanes_mult.is_none()
    }
}

impl Statement {
    pub fn input<'a>(&self, id: usize, ss: &'a StatementSeq) -> anyhow::Result<&'a Statement> {
        let err = || anyhow::anyhow!("id {id} out of range");
        let name = self.inputs.get(id).ok_or_else(err)?;
        let err = || anyhow::anyhow!("name {name} wasn't defined");
        ss.stmts_index
            .get(name)
            .map(|&n| &ss.stmts[n])
            .ok_or_else(err)
    }
}

impl StatementSeq {
    pub fn try_push(&mut self, stmt: Statement) -> anyhow::Result<()> {
        assert_eq!(stmt.outputs.len(), stmt.outputs_types.len());
        for name in &stmt.outputs {
            anyhow::ensure!(!self.stmts_index.contains_key(name));
            anyhow::ensure!(stmt.outputs.iter().filter(|&out| out == name).count() == 1);
        }
        for name in &stmt.inputs {
            anyhow::ensure!(self.stmts_index.contains_key(name));
        }

        let idx = self.stmts.len();
        self.stmts.push(stmt);
        for name in &self.stmts[idx].outputs {
            self.stmts_index.insert(name.clone(), idx);
        }
        Ok(())
    }
}

impl Deref for StatementSeq {
    type Target = [Statement];

    fn deref(&self) -> &Self::Target {
        &self.stmts
    }
}

impl Serialize for StatementSeq {
    fn serialize<S>(&self, serializer: S) -> Result<S::Ok, S::Error>
    where
        S: serde::Serializer,
    {
        serializer.serialize_str(&self.to_string())
    }
}

impl<'de> Deserialize<'de> for StatementSeq {
    fn deserialize<D>(deserializer: D) -> Result<Self, D::Error>
    where
        D: serde::Deserializer<'de>,
    {
        let s = String::deserialize(deserializer)?;
        StatementSeq::parse(&s).map_err(serde::de::Error::custom)
    }
}

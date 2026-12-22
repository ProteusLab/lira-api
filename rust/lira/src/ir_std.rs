use std::str::FromStr;

use anyhow::Context;

use crate::*;

#[derive(Debug, Clone, Copy)]
pub enum StmtSpecificStd<'a> {
    Input {
        id: i32,
    },
    Output {
        id: i32,
        value: &'a str,
    },
    Read {
        rf: &'a RegisterFile,
        rsi: &'a str,
    },
    Write {
        rf: &'a RegisterFile,
        rsi: &'a str,
        value: &'a str,
    },
    CondWrite {
        rf: &'a RegisterFile,
        cond: &'a str,
        rsi: &'a str,
        value: &'a str,
    },
    Op {
        op: &'a Operation,
        args: &'a [String],
    },
    OpG {
        op: &'a str,
        args: &'a [String],
    },
    Env {
        env: &'a EnvironmentFunction,
        args: &'a [String],
    },
    CondEnv {
        env: &'a EnvironmentFunction,
        cond: &'a str,
        on_false: &'a [String],
        inputs: &'a [String],
    },
    Snippet {
        snippet: &'a Snippet,
        args: &'a [String],
    },
    Index {
        stride: usize,
    },
    Broadcast {
        value: &'a str,
    },
    ExtractFirst {
        value: &'a str,
    },
    ExtendZero {
        value: &'a str,
    },
    ExtendOnes {
        value: &'a str,
    },
    Const {
        value: i32,
    },
    DynConst {
        name: &'a str,
    },
    Gather {
        value: &'a str,
        index: &'a str,
        default: &'a str,
    },
    Cvi {
        base: &'a str,
        condition: &'a str,
        value: &'a str,
        index: &'a str,
    },
    Fold {
        op: &'a Operation,
        args: &'a [String],
    },
    Scan {
        op: &'a Operation,
        args: &'a [String],
    },
    SysRegRead {
        sr: &'a SystemRegister,
        field: Option<&'a str>,
    },
    CondSysRegRead {
        sr: &'a SystemRegister,
        field: Option<&'a str>,
        cond: &'a str,
        fallback: &'a str,
    },
    SysRegWrite {
        sr: &'a SystemRegister,
        field: Option<&'a str>,
        value: &'a str,
    },
    CondSysRegWrite {
        sr: &'a SystemRegister,
        field: Option<&'a str>,
        cond: &'a str,
        value: &'a str,
    },
    CondPCRead {
        cond: &'a str,
        fallback: &'a str,
    },
    CondPCWrite {
        cond: &'a str,
        value: &'a str,
    },
    String {
        text: &'a str,
    },
    Whitespace,
    DynString {
        name: &'a str,
    },
    TableStr {
        table: &'a TableStr,
        index: &'a str,
    },
    Format {
        value: &'a str,
    },
}

fn parse_sys_reg<'a>(
    idx: &'a ArchIndex<'a>,
    spec: &'a str,
) -> anyhow::Result<(&'a SystemRegister, Option<&'a str>)> {
    let (name, field) = match spec.split_once('.') {
        Some((name, field)) => (name, Some(field)),
        None => (spec, None),
    };
    let sr = idx
        .sr
        .get(name)
        .ok_or_else(|| anyhow::anyhow!("no system register {name}"))?;
    Ok((sr, field))
}

impl Statement {
    pub fn as_stmt<'a>(&'a self, idx: &'a ArchIndex<'a>) -> anyhow::Result<StmtSpecificStd<'a>> {
        self.as_stmt_(idx).with_context(|| self.to_string())
    }
    pub fn as_stmt_<'a>(&'a self, idx: &'a ArchIndex<'a>) -> anyhow::Result<StmtSpecificStd<'a>> {
        macro_rules! get {
            ($field:ident) => {
                idx.$field.get(self.specifier.as_str()).ok_or_else(|| {
                    anyhow::anyhow!("no {} {}", stringify!($field), self.specifier)
                })?
            };
        }
        Ok(match StmtKind::from_str(&self.kind)? {
            StmtKind::Index => {
                anyhow::ensure!(self.inputs.is_empty());
                let stride = self.specifier.parse()?;
                StmtSpecificStd::Index { stride }
            }

            StmtKind::Const => {
                anyhow::ensure!(self.inputs.is_empty());
                let value = self.specifier.parse()?;
                StmtSpecificStd::Const { value }
            }
            StmtKind::DynConst => {
                anyhow::ensure!(self.inputs.is_empty());
                let name = &self.specifier;
                StmtSpecificStd::DynConst { name }
            }

            StmtKind::Input => {
                anyhow::ensure!(self.inputs.is_empty());
                let id = self.specifier.parse()?;
                StmtSpecificStd::Input { id }
            }
            StmtKind::Output => {
                anyhow::ensure!(self.inputs.len() == 1);
                let id = self.specifier.parse()?;
                let value = &self.inputs[0];
                StmtSpecificStd::Output { id, value }
            }

            StmtKind::Read => {
                anyhow::ensure!(self.inputs.len() == 1);
                let rf = get!(rf);
                let rsi = self.inputs[0].as_str();
                StmtSpecificStd::Read { rf, rsi }
            }
            StmtKind::Write => {
                anyhow::ensure!(self.inputs.len() == 2);
                let rf = get!(rf);
                let rsi = &self.inputs[0];
                let value = &self.inputs[1];
                StmtSpecificStd::Write { rf, rsi, value }
            }
            StmtKind::CondWrite => {
                anyhow::ensure!(self.inputs.len() == 3);
                let rf = get!(rf);
                StmtSpecificStd::CondWrite {
                    rf,
                    cond: self.inputs[0].as_str(),
                    rsi: self.inputs[1].as_str(),
                    value: self.inputs[2].as_str(),
                }
            }

            StmtKind::Op => {
                let op = get!(op);
                let args = &self.inputs[..];
                StmtSpecificStd::Op { op, args }
            }
            StmtKind::OpG => {
                let op = self.specifier.as_str();
                let args = &self.inputs[..];
                StmtSpecificStd::OpG { op, args }
            }

            StmtKind::Env => {
                let env = get!(env);
                let args = &self.inputs[..];
                StmtSpecificStd::Env { env, args }
            }
            StmtKind::CondEnv => {
                let env = get!(env);
                anyhow::ensure!(self.inputs.len() == 1 + env.outputs.len() + env.inputs.len());
                anyhow::ensure!(self.outputs.len() == env.outputs.len());
                let cond = &self.inputs[0];
                let on_false = &self.inputs[1..1 + env.outputs.len()];
                let inputs = &self.inputs[1 + env.outputs.len()..];
                StmtSpecificStd::CondEnv {
                    env,
                    cond,
                    on_false,
                    inputs,
                }
            }

            StmtKind::Snippet => {
                let snippet = get!(snippet);
                let args = &self.inputs[..];
                StmtSpecificStd::Snippet { snippet, args }
            }
            StmtKind::Broadcast => {
                anyhow::ensure!(self.inputs.len() == 1);
                StmtSpecificStd::Broadcast {
                    value: self.inputs[0].as_str(),
                }
            }
            StmtKind::ExtractFirst => {
                anyhow::ensure!(self.inputs.len() == 1);
                StmtSpecificStd::ExtractFirst {
                    value: self.inputs[0].as_str(),
                }
            }
            StmtKind::ExtendZero => {
                anyhow::ensure!(self.inputs.len() == 1);
                StmtSpecificStd::ExtendZero {
                    value: self.inputs[0].as_str(),
                }
            }
            StmtKind::ExtendOnes => {
                anyhow::ensure!(self.inputs.len() == 1);
                StmtSpecificStd::ExtendOnes {
                    value: self.inputs[0].as_str(),
                }
            }
            StmtKind::Gather => {
                anyhow::ensure!(self.inputs.len() == 3);
                let value = self.inputs[0].as_str();
                let index = self.inputs[1].as_str();
                let default = self.inputs[2].as_str();
                StmtSpecificStd::Gather {
                    value,
                    index,
                    default,
                }
            }
            StmtKind::Cvi => {
                anyhow::ensure!(self.inputs.len() == 4);
                StmtSpecificStd::Cvi {
                    base: self.inputs[0].as_str(),
                    condition: self.inputs[1].as_str(),
                    value: self.inputs[2].as_str(),
                    index: self.inputs[3].as_str(),
                }
            }

            StmtKind::FoldOp => {
                let op = get!(op);
                let args = &self.inputs[..];
                StmtSpecificStd::Fold { op, args }
            }
            StmtKind::ScanOp => {
                let op = get!(op);
                let args = &self.inputs[..];
                StmtSpecificStd::Scan { op, args }
            }

            StmtKind::SysRegRead => {
                anyhow::ensure!(self.inputs.is_empty());
                let (sr, field) = parse_sys_reg(idx, &self.specifier)?;
                StmtSpecificStd::SysRegRead { sr, field }
            }
            StmtKind::CondSysRegRead => {
                anyhow::ensure!(self.inputs.len() == 2);
                let (sr, field) = parse_sys_reg(idx, &self.specifier)?;
                StmtSpecificStd::CondSysRegRead {
                    sr,
                    field,
                    cond: self.inputs[0].as_str(),
                    fallback: self.inputs[1].as_str(),
                }
            }
            StmtKind::SysRegWrite => {
                anyhow::ensure!(self.inputs.len() == 1);
                let (sr, field) = parse_sys_reg(idx, &self.specifier)?;
                StmtSpecificStd::SysRegWrite {
                    sr,
                    field,
                    value: self.inputs[0].as_str(),
                }
            }
            StmtKind::CondSysRegWrite => {
                anyhow::ensure!(self.inputs.len() == 2);
                let (sr, field) = parse_sys_reg(idx, &self.specifier)?;
                StmtSpecificStd::CondSysRegWrite {
                    sr,
                    field,
                    cond: self.inputs[0].as_str(),
                    value: self.inputs[1].as_str(),
                }
            }

            StmtKind::CondPCRead => {
                anyhow::ensure!(self.inputs.len() == 2);
                StmtSpecificStd::CondPCRead {
                    cond: self.inputs[0].as_str(),
                    fallback: self.inputs[1].as_str(),
                }
            }
            StmtKind::CondPCWrite => {
                anyhow::ensure!(self.inputs.len() == 2);
                StmtSpecificStd::CondPCWrite {
                    cond: self.inputs[0].as_str(),
                    value: self.inputs[1].as_str(),
                }
            }

            StmtKind::String => {
                anyhow::ensure!(self.inputs.is_empty());
                StmtSpecificStd::String {
                    text: self.specifier.as_str(),
                }
            }
            StmtKind::Whitespace => {
                anyhow::ensure!(self.inputs.is_empty());
                StmtSpecificStd::Whitespace
            }
            StmtKind::DynString => {
                anyhow::ensure!(self.inputs.is_empty());
                StmtSpecificStd::DynString {
                    name: self.specifier.as_str(),
                }
            }
            StmtKind::TableStr => {
                anyhow::ensure!(self.inputs.len() == 1);
                let table = get!(tables_str);
                StmtSpecificStd::TableStr {
                    table,
                    index: self.inputs[0].as_str(),
                }
            }
            StmtKind::Format => {
                anyhow::ensure!(self.inputs.len() == 1);
                StmtSpecificStd::Format {
                    value: self.inputs[0].as_str(),
                }
            }

        })
    }
}

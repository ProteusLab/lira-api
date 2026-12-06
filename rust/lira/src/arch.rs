use serde::{Deserialize, Serialize};

use crate::*;

#[derive(Debug, Clone, Default, Serialize, Deserialize, PartialEq)]
pub struct Attribute {
    pub name: String,
    pub value: String,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize, PartialEq)]
pub struct Snippet {
    pub name: String,
    pub attributes: Vec<Attribute>,
    pub seq: StatementSeq,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize, PartialEq)]
pub struct Operation {
    pub name: String,
    pub attributes: Vec<Attribute>,
    pub inputs: Vec<usize>,
    pub outputs: Vec<usize>,
    pub semantic_base: Option<String>,
    pub semantic_func: Option<String>,
    pub semantic_table: Option<String>,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize, PartialEq)]
pub struct Register {
    pub name: String,
    pub attributes: Vec<Attribute>,
    pub width: Shape,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize, PartialEq)]
pub struct RegisterFile {
    pub name: String,
    pub attributes: Vec<Attribute>,
    pub reg_size: Shape,
    pub regs: Vec<Register>,
}

impl RegisterFile {
    pub fn reg_names(&self) -> Vec<&str> {
        self.regs.iter().map(|r| r.name.as_str()).collect()
    }

    pub fn regs_num(&self) -> usize {
        self.regs.len()
    }
}

#[derive(Debug, Clone, Default, Serialize, Deserialize, PartialEq)]
pub struct EnvironmentFunction {
    pub name: String,
    pub attributes: Vec<Attribute>,
    pub inputs: Vec<usize>,
    pub outputs: Vec<usize>,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize, PartialEq)]
pub struct SystemRegisterField {
    pub name: String,
    pub attributes: Vec<Attribute>,
    pub lsb: usize,
    pub msb: usize,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize, PartialEq)]
pub struct SystemRegister {
    pub name: String,
    pub attributes: Vec<Attribute>,
    pub size: usize,
    pub fields: Vec<SystemRegisterField>,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize, PartialEq)]
pub struct TableInt {
    pub name: String,
    pub attributes: Vec<Attribute>,
    pub values: Vec<usize>,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize, PartialEq)]
pub struct TableStr {
    pub name: String,
    pub attributes: Vec<Attribute>,
    pub values: Vec<String>,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize, PartialEq)]
pub struct InstructionEncoding {
    pub encoded_size: usize,
    pub const_encoding_part: usize,
    pub const_mask: usize,
    /// Names of snippets
    ///
    /// `[encoding_size -> operand_size]`
    pub decode: Vec<String>,
    /// Name of snippet
    ///
    /// `[operand_size] -> encoding_size`
    pub encode: String,
    /// Name of snippet
    ///
    /// `[encoding_size -> 1]`
    pub constraint_decode: String,
    /// Name of snippet
    ///
    /// `[operand_size] -> 1`
    pub constraint_encode: String,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize, PartialEq)]
pub struct InstructionSyntax {
    pub mnemonic: String,
    pub condition: String,
    pub syntax: String,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize, PartialEq)]
pub struct Instruction {
    pub name: String,
    pub attributes: Vec<Attribute>,
    pub operand_sizes: Vec<usize>,
    pub operand_names: Vec<String>,
    pub encoding: InstructionEncoding,
    pub syntaxes: Vec<InstructionSyntax>,
    pub semantic: String,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize, PartialEq)]
pub struct Arch {
    pub name: String,
    pub attributes: Vec<Attribute>,
    pub register_files: Vec<RegisterFile>,
    pub pc: Register,
    pub system_registers: Vec<SystemRegister>,
    pub environment_functions: Vec<EnvironmentFunction>,
    pub tables_int: Vec<TableInt>,
    pub tables_str: Vec<TableStr>,
    pub operations: Vec<Operation>,
    pub snippets: Vec<Snippet>,
    pub instructions: Vec<Instruction>,
}

impl Arch {
    pub fn register_file(&self, name: &str) -> Option<&RegisterFile> {
        self.register_files.iter().find(|rf| rf.name == name)
    }

    pub fn system_register(&self, name: &str) -> Option<&SystemRegister> {
        self.system_registers.iter().find(|sr| sr.name == name)
    }

    pub fn env_function(&self, name: &str) -> Option<&EnvironmentFunction> {
        self.environment_functions.iter().find(|ef| ef.name == name)
    }

    pub fn table_int(&self, name: &str) -> Option<&TableInt> {
        self.tables_int.iter().find(|t| t.name == name)
    }

    pub fn table_str(&self, name: &str) -> Option<&TableStr> {
        self.tables_str.iter().find(|t| t.name == name)
    }

    pub fn operation(&self, name: &str) -> Option<&Operation> {
        self.operations.iter().find(|op| op.name == name)
    }

    pub fn snippet(&self, name: &str) -> Option<&Snippet> {
        self.snippets.iter().find(|s| s.name == name)
    }

    pub fn instruction(&self, name: &str) -> Option<&Instruction> {
        self.instructions.iter().find(|i| i.name == name)
    }
}

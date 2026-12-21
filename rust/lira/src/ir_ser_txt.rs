use crate::*;

impl std::fmt::Display for Shape {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match &self.lanes_mult {
            Some(mult) => write!(f, "{}{}", self.lanes_base, mult),
            None => write!(f, "{}", self.lanes_base),
        }
    }
}

impl Shape {
    pub fn parse(s: &str) -> anyhow::Result<Self> {
        let prefix = s.bytes().take_while(u8::is_ascii_digit).count();
        anyhow::ensure!(prefix > 0, "invalid shape: {s:?}");
        Ok(Self {
            lanes_base: s[..prefix].parse()?,
            lanes_mult: (!s[prefix..].is_empty()).then(|| s[prefix..].to_string()),
        })
    }
}

impl std::fmt::Display for Statement {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        if self.shape != Shape::new_scalar() {
            write!(f, "{} ", self.shape)?;
        }
        for (typ, name) in self.outputs_types.iter().zip(&self.outputs) {
            write!(f, "{} {} ", typ, name)?;
        }
        write!(f, "= {} {}", self.kind, self.specifier)?;
        for input in &self.inputs {
            write!(f, " {}", input)?;
        }
        Ok(())
    }
}

impl Statement {
    pub fn parse(s: &str) -> anyhow::Result<Self> {
        let tokens: Vec<_> = s.split_whitespace().collect();
        let equal = tokens
            .iter()
            .position(|&token| token == "=")
            .ok_or_else(|| anyhow::anyhow!("expected standalone '='"))?;
        let (mut left, right) = (&tokens[..equal], &tokens[equal + 1..]);
        let shape = if left.len() % 2 == 1 {
            let shape = Shape::parse(left[0])?;
            left = &left[1..];
            shape
        } else {
            Shape::new_scalar()
        };
        anyhow::ensure!(
            right.len() >= 2,
            "expected statement kind and specifier after '='"
        );
        let kind = right[0].parse()?;
        let specifier = right[1].to_string();
        let inputs = right[2..].iter().map(|s| s.to_string()).collect();

        let mut outputs_types = Vec::new();
        let mut outputs = Vec::new();
        for chunk in left.chunks_exact(2) {
            anyhow::ensure!(
                chunk[0].bytes().all(|b| b.is_ascii_digit()),
                "expected decimal bit widths"
            );
            outputs_types.push(chunk[0].parse()?);
            outputs.push(chunk[1].to_string());
        }

        Ok(Statement {
            shape,
            outputs,
            outputs_types,
            kind,
            specifier,
            inputs,
        })
    }
}

impl std::fmt::Display for StatementSeq {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        for stmt in self.iter() {
            writeln!(f, "{}", stmt)?;
        }
        Ok(())
    }
}

impl StatementSeq {
    pub fn parse(s: &str) -> anyhow::Result<Self> {
        let mut seq = StatementSeq::default();
        for raw in s
            .lines()
            .filter(|line| !line.trim().is_empty() && !line.trim_start().starts_with('#'))
        {
            let stmt = Statement::parse(raw.trim())?;
            seq.try_push(stmt)?;
        }
        Ok(seq)
    }
}

#[test]
fn empty_sequence() {
    assert_eq!(StatementSeq::default().to_string(), "");
}

#[test]
fn deserialize_complex_statement() {
    let stmt_txt = "8 5 x 6 y = op.g add v1 a b c";
    let stmt_ir = Statement::parse(stmt_txt).unwrap();
    let stmt_txt2 = stmt_ir.to_string();
    assert_eq!(stmt_txt, stmt_txt2);
}

#[test]
fn stmt_seq() {
    let text = "\
4 1 a 2 x 3 y 4 z = env load
2c 3 b = env store x y z
2c 3 e = env store x y z
= string #
  # comment
";
    let ir = StatementSeq::parse(text).unwrap();
    let text2 = ir.to_string();
    assert_eq!(text2, text.replace("  # comment\n", ""));
}

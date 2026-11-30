//! Standard architectural attributes.

use crate::arch::Attribute;

/// The program-counter register attribute.
pub fn pc() -> Attribute {
    Attribute {
        name: "pc".into(),
        value: String::new(),
    }
}

/// The hardwired-zero register attribute.
pub fn zero() -> Attribute {
    Attribute {
        name: "zero".into(),
        value: String::new(),
    }
}

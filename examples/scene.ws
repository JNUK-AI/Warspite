// WS-05. Each authority is independent of the other two.
capability Selection { fn select(id: int) -> bool; }
capability Visibility { fn filter(mask: int) -> bool; }
capability Highlight { fn highlight(id: int) -> bool; }

// REQ-SCENE-001. The host checks membership before mutation.
fn select(host: Selection, id: int) -> bool {
  if id < 0 || id > 4096 { return false; }
  return host.select(id);
}

// REQ-SCENE-002. Each bit enables one view.
fn filter(host: Visibility, mask: int) -> bool {
  if mask < 0 || mask > 7 { return false; }
  return host.filter(mask);
}

// REQ-SCENE-003. Zero clears the highlight.
fn highlight(host: Highlight, id: int) -> bool {
  if id < 0 || id > 4096 { return false; }
  return host.highlight(id);
}

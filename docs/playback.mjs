// The overview is a manual stop. A run visits only years with citations.
export function player({frames,current,show,status,clock=globalThis}) {
  let timer=null;
  function pause() {
    if (timer!==null) clock.clearTimeout(timer);
    timer=null;
    status(false);
  }
  function seek(year) {
    if (timer!==null) clock.clearTimeout(timer);
    timer=null;
    show(year);
    status(false);
  }
  function advance() {
    const years=frames();
    const index=years.indexOf(current());
    if (index===years.length-1) return pause();
    timer=clock.setTimeout(()=>{
      show(years[index+1]);
      advance();
    },2400);
    status(true);
  }
  function toggle() {
    if (timer!==null) return pause();
    const years=frames();
    if (!years.length) return;
    if (!years.includes(current()) || current()===years.at(-1)) {
      show(years.find(y=>y>current())??years[0]);
    }
    advance();
  }
  return {toggle,seek,pause};
}

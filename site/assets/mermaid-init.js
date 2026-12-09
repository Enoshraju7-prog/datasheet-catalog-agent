// Draws the ```mermaid blocks in the study-brutal palette (diagrams stay on light paper in both themes).
(function () {
  function init() {
    if (!window.mermaid) return;
    window.mermaid.initialize({
      startOnLoad: false,
      securityLevel: 'strict',
      theme: 'base',
      fontFamily: 'Inter, system-ui, sans-serif',
      flowchart: { curve: 'linear', padding: 14 },
      themeVariables: {
        background: '#fffdf7', mainBkg: '#dfe5ff', primaryColor: '#dfe5ff', primaryBorderColor: '#141414', primaryTextColor: '#141414',
        secondaryColor: '#c8efe0', secondaryBorderColor: '#141414', secondaryTextColor: '#141414',
        tertiaryColor: '#fbe6a2', tertiaryBorderColor: '#141414', tertiaryTextColor: '#141414',
        lineColor: '#141414', textColor: '#141414', nodeBorder: '#141414', clusterBkg: '#f4efe3', clusterBorder: '#141414',
        edgeLabelBackground: '#fffdf7', titleColor: '#141414', noteBkgColor: '#fbe6a2', noteBorderColor: '#141414', noteTextColor: '#141414',
        actorBkg: '#dfe5ff', actorBorder: '#141414', actorTextColor: '#141414', signalColor: '#141414', signalTextColor: '#141414',
        labelBoxBkgColor: '#fbe6a2', labelBoxBorderColor: '#141414', fontSize: '15px'
      }
    });
    window.mermaid.run({ querySelector: 'pre.mermaid' }).catch(function (e) { console.warn('mermaid', e); });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();

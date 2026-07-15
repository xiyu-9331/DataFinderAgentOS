// app/static/js/base.js
document.addEventListener('DOMContentLoaded', function () {

    // 表单前端验证
    var forms = document.querySelectorAll('form');
    forms.forEach(function (form) {
        form.addEventListener('submit', function (e) {
            var inputs = form.querySelectorAll('input[required]');
            for (var i = 0; i < inputs.length; i++) {
                if (!inputs[i].value.trim()) {
                    e.preventDefault();
                    inputs[i].focus();
                    inputs[i].style.borderColor = '#e74c3c';
                    return;
                }
                inputs[i].style.borderColor = '';
            }
        });
    });

    // 简易趋势图（Canvas）
    var canvas = document.getElementById('trendChart');
    if (canvas) {
        drawTrendChart(canvas);
    }
});


function drawTrendChart(canvas) {
    var ctx = canvas.getContext('2d');
    var w = canvas.width = canvas.offsetWidth;
    var h = canvas.height = canvas.offsetHeight;

    // 模拟7天数据
    var data = [12, 19, 8, 25, 14, 30, 22];
    var labels = ['周一', '周二', '周三', '周四', '周五', '周六', '周日'];

    var padding = 40;
    var maxVal = Math.max.apply(null, data);
    var stepX = (w - padding * 2) / (data.length - 1);

    // 画网格线
    ctx.strokeStyle = '#eee';
    ctx.lineWidth = 1;
    for (var i = 0; i < 5; i++) {
        var y = padding + (h - padding * 2) * i / 4;
        ctx.beginPath();
        ctx.moveTo(padding, y);
        ctx.lineTo(w - padding, y);
        ctx.stroke();
    }

    // 画折线
    ctx.strokeStyle = '#4a9eff';
    ctx.lineWidth = 2;
    ctx.beginPath();
    for (var i = 0; i < data.length; i++) {
        var x = padding + i * stepX;
        var y = h - padding - (data[i] / maxVal) * (h - padding * 2);
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
    }
    ctx.stroke();

    // 画数据点
    ctx.fillStyle = '#4a9eff';
    for (var i = 0; i < data.length; i++) {
        var x = padding + i * stepX;
        var y = h - padding - (data[i] / maxVal) * (h - padding * 2);
        ctx.beginPath();
        ctx.arc(x, y, 4, 0, Math.PI * 2);
        ctx.fill();
    }

    // 画标签
    ctx.fillStyle = '#999';
    ctx.font = '12px Microsoft YaHei';
    ctx.textAlign = 'center';
    for (var i = 0; i < labels.length; i++) {
        var x = padding + i * stepX;
        ctx.fillText(labels[i], x, h - 12);
    }
}

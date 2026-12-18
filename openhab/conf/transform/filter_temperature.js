(function(data) {
    try {
        var obj = JSON.parse(data);
        var value = obj.value;

        if (typeof value !== "number" ||
            !Number.isFinite(value) ||
            obj.unit !== "C" ||
            value < -40 ||
            value > 60) {
            return null;
        }

        return String(value);
    } catch (e) {
        return null;
    }
})(input);

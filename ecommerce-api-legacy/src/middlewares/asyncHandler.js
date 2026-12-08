// Express 4 não encaminha rejeições de handlers async: este wrapper manda o erro para next().
function asyncHandler(handler) {
    return (req, res, next) => Promise.resolve(handler(req, res, next)).catch(next);
}

module.exports = asyncHandler;

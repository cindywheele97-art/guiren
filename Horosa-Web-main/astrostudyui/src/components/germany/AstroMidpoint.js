import { Component } from 'react';
import { Row, Col, Tabs, Select } from 'antd';
import MidpointMain from './MidpointMain';
import request from '../../utils/request';
import * as Constants from '../../utils/constants';
import { randomStr, } from '../../utils/helper';
import styles from '../../css/styles.less';

function fieldsToParams(fields){
	const params = {
		date: fields.date.value.format('YYYY/MM/DD'),
		time: fields.time.value.format('HH:mm:ss'),
		zone: fields.zone.value,
		lat: fields.lat.value,
		lon: fields.lon.value,
		gpsLat: fields.gpsLat.value,
		gpsLon: fields.gpsLon.value,
		hsys: fields.hsys.value,
		zodiacal: fields.zodiacal.value,
		tradition: fields.tradition.value,
		strongRecption: fields.strongRecption.value,
		simpleAsp: fields.simpleAsp.value,
		virtualPointReceiveAsp: fields.virtualPointReceiveAsp.value,
		predictive: 0,
		name: fields.name.value,
		pos: fields.pos.value,
	};

	return params;
}

class AstroMidpoint extends Component{
	constructor(props) {
		super(props);
		this.state = {
			midpoints: null,
		};

		this.unmounted = false;

		this.requestChart = this.requestChart.bind(this);
		this.genParams = this.genParams.bind(this);
		this.onFieldsChange = this.onFieldsChange.bind(this);
		this.requestChartObj = this.requestChartObj.bind(this);

		if(this.props.hook){
			this.props.hook.fun = ()=>{
				if(this.unmounted){
					return;
				}
				this.requestChartObj(this.props.fields);
			};
		}

	}

	async requestChart(params){
		const data = await request(`${Constants.ServerRoot}/germany/midpoint`, {
			body: JSON.stringify(params),
		});
		const result = data[Constants.ResultKey]

		const st = {
			midpoints: result,
		};

		this.setState(st);
	}

	requestChartObj(fields){
		let params = null;
		if(fields){
			params = fieldsToParams(fields);
		}else{
			params = this.genParams();
		}
		this.requestChart(params);
	}

	genParams(){
		let fields = this.props.fields;
		let params = fieldsToParams(fields);
		return params;
	}

	onFieldsChange(values){
		let flds = {
			...this.props.fields,
			...values
		};
		this.requestChartObj(flds);

		if(this.props.onChange){
			this.props.onChange(values);
		}		
	}

	componentDidMount(){
		this.unmounted = false;
	}

	componentWillUnmount(){
		this.unmounted = true;
	}

	render(){
		let fields = this.props.fields;
		let height = this.props.height ? this.props.height : 760;
		let chartObj = {
			midpoints: this.state.midpoints,
			chartObj: this.props.chart,
		}

		return (
			<div>
				<MidpointMain 
					value={chartObj} 
					onChange={this.onFieldsChange}
					fields={fields} 
					height={height} 
					chartDisplay={this.props.chartDisplay}
					planetDisplay={this.props.planetDisplay}
					lotsDisplay={this.props.lotsDisplay}
				/>
			</div>
		);
	}
}

export default AstroMidpoint;
